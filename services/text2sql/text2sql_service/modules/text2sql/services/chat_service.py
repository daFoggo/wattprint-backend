import logging
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from langchain_core.exceptions import OutputParserException
from openai import OpenAIError
from sqlalchemy.orm import Session

from text2sql_service.agent.get_chat_completion import get_chat_completion
from text2sql_service.agent.get_chat_text import get_chat_text
from text2sql_service.agent.get_embedding_models import OpenRouterEmbedding
from text2sql_service.agent.prompts.prompt_synthesize import synthesize_prompt
from text2sql_service.common.base_model import utc_now
from text2sql_service.settings import settings

from ..models import ChatCheckpoint
from ..repositories import ChatCheckpointRepository, QdrantRepository
from ..schemas import (
    CandidateOut,
    ChatHistoryTurnIn,
    ChatOut,
    KnowledgeHitOut,
    PreprocessedQuestionOut,
    PreprocessOut,
    QuestionAnswerOut,
    QuestionKnowledgeOut,
)
from ..utils.exceptions import (
    Text2SqlAgentUnavailableError,
    Text2SqlClarificationNotFoundError,
)
from ..utils.topics import COLUMN, EXPERT_RULE, GLOSSARY, TABLE
from .chat_events import Emit, UnmaskingEmit, unmasked_answer
from .chat_graph import ChatGraphContext, ChatRun, TextCallback, never, run_chat_graph
from .display_format import today_label
from .pii_masker import PiiMasker, anonymous_placeholders
from .retrieval_service import RetrievalService
from .text2sql_agent_service import EMPTY_ANSWER, AgentRun, Text2SqlAgentService
from .topic_search_service import TopicSearchService

logger = logging.getLogger("text2sql.chat")

HISTORY_ANSWER_LENGTH = 500
HISTORY_LIMIT = 6
MAX_PARALLEL_CALLS = 4
TOP_K = 5
KNOWLEDGE_TOPICS = (
    ("tables", TABLE),
    ("columns", COLUMN),
    ("glossary", GLOSSARY),
    ("expert_rules", EXPERT_RULE),
)

Completion = Callable[[str, dict[str, Any]], dict[str, Any]]
TextCompletion = Callable[[str, dict[str, Any], TextCallback | None], str]


@dataclass(frozen=True)
class HistoryTurn:
    question: str
    answer: str | None


@dataclass(frozen=True)
class PausedRun:
    id: UUID
    connection_id: UUID
    user_id: str | None
    snapshot: bytes
    expires_at: datetime
    masked_values: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class SavedPause:
    id: UUID
    expires_at: datetime


@dataclass(frozen=True)
class PreparedChat:
    connection_id: UUID
    question: str
    user_id: str | None
    history: Sequence[ChatHistoryTurnIn]
    agent_run: AgentRun
    paused: PausedRun | None


@dataclass(frozen=True)
class TurnOutcome:
    status: str
    answer: str
    clarification_question: str | None = None
    clarification_options: list[str] = field(default_factory=list)

    def unmasked(self, masker: PiiMasker) -> TurnOutcome:
        return TurnOutcome(
            self.status,
            masker.unmask(self.answer),
            masker.unmask(self.clarification_question) if self.clarification_question else None,
            [masker.unmask(option) for option in self.clarification_options],
        )


def turn_outcome(run: ChatRun) -> TurnOutcome:
    clarification = run.clarification
    if clarification is not None:
        return TurnOutcome(
            "needs_clarification",
            clarification.question,
            clarification.question,
            list(clarification.options),
        )
    return TurnOutcome("answered", run.state["answer"])


def clip(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    cut = text[:limit]
    head = cut.rsplit(None, 1)[0] if " " in cut or "\n" in cut else cut
    return (head or cut).rstrip() + "…"


def execution_stages(depends_on: Sequence[Sequence[int]]) -> list[list[int]]:
    levels: list[int] = []
    for dependencies in depends_on:
        levels.append(1 + max((levels[dependency - 1] for dependency in dependencies), default=-1))
    return [
        [position for position, level in enumerate(levels, start=1) if level == stage]
        for stage in range(max(levels, default=-1) + 1)
    ]


class ChatService:
    def __init__(
        self,
        session: Session,
        index: QdrantRepository,
        embedding: OpenRouterEmbedding,
        completion: Completion = get_chat_completion,
        agent: Text2SqlAgentService | None = None,
        checkpoints: ChatCheckpointRepository | None = None,
        text_completion: TextCompletion = get_chat_text,
    ) -> None:
        self.session = session
        self.embedding = embedding
        self.completion = completion
        self.text_completion = text_completion
        self.agent = agent or Text2SqlAgentService(session)
        self.checkpoints = checkpoints or ChatCheckpointRepository(session)
        self.retrieval = RetrievalService(session, index, embedding)
        self.topic_search = TopicSearchService(session, index, embedding)

    def chat(
        self,
        connection_id: UUID,
        question: str,
        chat_history: Sequence[ChatHistoryTurnIn],
        user_id: str | None = None,
        resume_id: UUID | None = None,
    ) -> ChatOut:
        return self.execute(self.prepare(connection_id, question, chat_history, user_id, resume_id))

    def prepare(
        self,
        connection_id: UUID,
        question: str,
        chat_history: Sequence[ChatHistoryTurnIn],
        user_id: str | None = None,
        resume_id: UUID | None = None,
    ) -> PreparedChat:
        user = (user_id or "").strip() or None
        paused = self._claim(resume_id, connection_id, user) if resume_id is not None else None
        history = [] if paused is not None else chat_history
        agent_run = self.agent.start(connection_id)
        if paused is not None and paused.masked_values:
            # Lượt chạy tiếp dùng lại nhãn của lượt đang chờ để thay đúng nhãn đã có trong snapshot.
            agent_run.masker = PiiMasker(values=paused.masked_values)
        if paused is not None:
            self.session.commit()
        return PreparedChat(connection_id, question, user, history, agent_run, paused)

    def execute(
        self,
        prepared: PreparedChat,
        emit: Emit | None = None,
        should_stop: Callable[[], bool] = never,
    ) -> ChatOut:
        connection_id, user, paused = prepared.connection_id, prepared.user_id, prepared.paused
        thread_id = paused.id if paused is not None else uuid4()
        masker: PiiMasker = prepared.agent_run.masker
        # Graph và LLM chỉ thấy nhãn thay thế; chữ gửi người dùng được thay về giá trị thật.
        shown_emit = UnmaskingEmit(emit, masker) if emit is not None else None
        try:
            today = prepared.agent_run.today

            def synthesize(
                preprocess: PreprocessOut,
                answers: list[QuestionAnswerOut],
                on_text: TextCallback | None = None,
            ) -> str:
                return self._synthesize(preprocess, answers, on_text, today)

            result = run_chat_graph(
                ChatGraphContext(
                    preprocess=lambda: self.preprocess(
                        connection_id, prepared.question, prepared.history, user
                    ),
                    answer_question=prepared.agent_run.answer,
                    synthesize=synthesize,
                    should_stop=should_stop,
                    streaming=emit is not None,
                ),
                str(thread_id),
                reply=prepared.question if paused is not None else None,
                snapshot=paused.snapshot if paused is not None else None,
                on_event=shown_emit,
            )
            state = result.state
            # State của graph giữ nhãn (gửi tiếp cho LLM); bản trả là giá trị thật.
            answers = [
                unmasked_answer(state["answers"][position], masker)
                for position in sorted(state.get("answers", {}))
            ]
            masked = turn_outcome(result)
            outcome = masked.unmasked(masker)
            hidden = anonymous_placeholders(masked.answer)
            history_answer = hidden if hidden != outcome.answer else None
            pause = None
            if result.snapshot is not None:
                pause = self._save_pause(
                    thread_id, connection_id, user, result.snapshot, masker.values
                )
                self.session.commit()
        except Exception:
            if paused is not None:
                self._restore(paused)
            raise
        return ChatOut(
            answer=outcome.answer,
            status=outcome.status,
            clarification_question=outcome.clarification_question,
            clarification_options=outcome.clarification_options,
            resume_id=pause.id if pause else None,
            resume_expires_at=pause.expires_at if pause else None,
            preprocess=state["preprocess"],
            answers=answers,
            history_answer=history_answer,
        )

    def _claim(self, resume_id: UUID, connection_id: UUID, user_id: str | None) -> PausedRun:
        row = self.checkpoints.locked(resume_id, utc_now())
        if row is None or (row.connection_id, row.user_id) != (connection_id, user_id):
            raise Text2SqlClarificationNotFoundError()
        paused = PausedRun(
            id=row.id,
            connection_id=row.connection_id,
            user_id=row.user_id,
            snapshot=row.snapshot,
            expires_at=row.expires_at,
            masked_values=dict(row.masked_values or {}),
        )
        self.checkpoints.remove(row)
        return paused

    def _save_pause(
        self,
        thread_id: UUID,
        connection_id: UUID,
        user_id: str | None,
        snapshot: bytes,
        masked_values: dict[str, str] | None = None,
    ) -> SavedPause:
        now = utc_now()
        expires_at = now + timedelta(minutes=settings.text2sql_clarification_ttl_minutes)
        self.checkpoints.purge_expired(now)
        self.checkpoints.add(
            ChatCheckpoint(
                id=thread_id,
                connection_id=connection_id,
                user_id=user_id,
                snapshot=snapshot,
                expires_at=expires_at,
                masked_values=masked_values or None,
            )
        )
        return SavedPause(thread_id, expires_at)

    def _restore(self, paused: PausedRun) -> None:
        try:
            self.session.rollback()
            self.checkpoints.add(
                ChatCheckpoint(
                    id=paused.id,
                    connection_id=paused.connection_id,
                    user_id=paused.user_id,
                    snapshot=paused.snapshot,
                    expires_at=paused.expires_at,
                )
            )
            self.session.commit()
        except Exception:
            logger.exception("Không khôi phục được câu hỏi lại %s", paused.id)
            self.session.rollback()

    def preprocess(
        self,
        connection_id: UUID,
        question: str,
        chat_history: Sequence[ChatHistoryTurnIn],
        user_id: str | None = None,
    ) -> PreprocessOut:
        rewrite = self._complete(
            "rewrite", {"question": question, "chat_history": self._history(chat_history)}
        )
        questions = rewrite["sub_questions"] or [
            {"question": rewrite["rewritten_question"], "depends_on": []}
        ]
        texts = [item["question"] for item in questions]
        with ThreadPoolExecutor(max_workers=min(len(texts), MAX_PARALLEL_CALLS)) as pool:
            intent_futures = [
                pool.submit(self._complete, "intent_classify", {"question": text}) for text in texts
            ]
            knowledge = self._retrieve(connection_id, texts)
            intents = [future.result() for future in intent_futures]
        return PreprocessOut(
            rewritten_question=rewrite["rewritten_question"],
            is_split=bool(rewrite["sub_questions"]),
            execution_mode=rewrite["execution_mode"],
            questions=[
                PreprocessedQuestionOut(
                    position=position,
                    question=item["question"],
                    depends_on=item["depends_on"],
                    question_type=intent["question_type"],
                    business_concepts=intent["business_concepts"],
                    knowledge=item_knowledge,
                )
                for position, (item, intent, item_knowledge) in enumerate(
                    zip(questions, intents, knowledge, strict=True), start=1
                )
            ],
            stages=execution_stages([item["depends_on"] for item in questions]),
        )

    def _retrieve(self, connection_id: UUID, texts: list[str]) -> list[QuestionKnowledgeOut]:
        vectors = self.embedding.embed(texts)
        return [
            self._knowledge(connection_id, text, vector)
            for text, vector in zip(texts, vectors, strict=True)
        ]

    def _knowledge(
        self, connection_id: UUID, text: str, vector: list[float]
    ) -> QuestionKnowledgeOut:
        metrics = self.retrieval.search(connection_id, text, TOP_K, vector=vector).candidates
        hits = {
            field: self._hits(connection_id, topic, text, vector)
            for field, topic in KNOWLEDGE_TOPICS
        }
        return QuestionKnowledgeOut(
            metrics=[CandidateOut.model_validate(candidate.__dict__) for candidate in metrics],
            **hits,
        )

    def _hits(
        self, connection_id: UUID, topic: str, text: str, vector: list[float]
    ) -> list[KnowledgeHitOut]:
        outcome = self.topic_search.search(connection_id, topic, text, TOP_K, vector=vector)
        return [
            KnowledgeHitOut(
                entity_id=hit.entity_id,
                table_id=hit.table_id,
                name=hit.name,
                display_name=hit.display_name,
                text=hit.text,
                score=hit.score,
            )
            for hit in outcome.hits
        ]

    def _history(self, chat_history: Sequence[ChatHistoryTurnIn]) -> list[HistoryTurn]:
        return [
            HistoryTurn(
                question=turn.question,
                answer=clip(turn.answer, HISTORY_ANSWER_LENGTH) if turn.answer else None,
            )
            for turn in list(chat_history)[-HISTORY_LIMIT:]
        ]

    def _synthesize(
        self,
        preprocess: PreprocessOut,
        answers: list[QuestionAnswerOut],
        on_text: TextCallback | None = None,
        today: date | None = None,
    ) -> str:
        types = {item.position: item.question_type for item in preprocess.questions}
        params = {
            "question": preprocess.rewritten_question,
            "today": today_label(today or date.today()),
            "answers": [
                {
                    "position": item.position,
                    "question": item.question,
                    "question_type": types.get(item.position),
                    "answer": item.answer,
                }
                for item in answers
            ],
        }
        try:
            text = self.text_completion(synthesize_prompt, params, on_text)
        except OpenAIError as error:
            logger.warning("LLM task 'synthesize' lỗi: %s", type(error).__name__)
            raise Text2SqlAgentUnavailableError() from error
        return text or EMPTY_ANSWER

    def _complete(self, task: str, params: dict[str, Any]) -> dict[str, Any]:
        try:
            return self.completion(task, params)
        except (OutputParserException, OpenAIError) as error:
            logger.warning("LLM task '%s' lỗi: %s", task, type(error).__name__)
            raise Text2SqlAgentUnavailableError() from error
