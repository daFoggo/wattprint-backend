import asyncio
from collections.abc import Sequence
from typing import Protocol

import httpx

from text2sql_service.settings import settings

from ..utils.exceptions import Text2SqlRerankUnavailableError


class Reranker(Protocol):
    async def rerank(
        self, question: str, passages: Sequence[str], subject: str = "metric"
    ) -> list[float]: ...


QUESTION_NAME = "relevance"
INSTRUCTIONS = (
    "Đánh giá {noun} dưới đây có giúp trả lời câu hỏi của người dùng hay không. "
    "Chỉ xét ý nghĩa nghiệp vụ, không xét cách cài đặt kỹ thuật."
)
SUBJECTS: dict[str, tuple[str, list[str]]] = {
    "metric": (
        "metric (chỉ số)",
        [
            "Không liên quan: metric đo một đại lượng khác với điều câu hỏi cần biết.",
            "Liên quan một phần: cùng chủ đề nhưng không đo đúng đại lượng được hỏi.",
            "Trả lời trực tiếp: metric đo đúng đại lượng mà câu hỏi cần biết.",
        ],
    ),
    "table": (
        "bảng dữ liệu",
        [
            "Không liên quan: bảng không chứa dữ liệu mà câu hỏi cần.",
            "Liên quan một phần: bảng cùng chủ đề nhưng thiếu dữ liệu chính cần để trả lời.",
            "Trả lời trực tiếp: bảng chứa dữ liệu cần để trả lời câu hỏi.",
        ],
    ),
    "column": (
        "cột dữ liệu",
        [
            "Không liên quan: cột không mang thông tin câu hỏi cần.",
            "Liên quan một phần: cột có liên quan nhưng không phải thông tin chính được hỏi.",
            "Trả lời trực tiếp: cột chính là thông tin hoặc điều kiện lọc mà câu hỏi nhắc tới.",
        ],
    ),
    "glossary": (
        "thuật ngữ nghiệp vụ",
        [
            "Không liên quan: thuật ngữ không xuất hiện hoặc không cần để hiểu câu hỏi.",
            "Liên quan một phần: thuật ngữ gần nghĩa nhưng không phải khái niệm câu hỏi dùng.",
            "Trả lời trực tiếp: câu hỏi dùng đúng khái niệm này hoặc từ đồng nghĩa của nó.",
        ],
    ),
    "expert_rule": (
        "quy tắc chuyên gia",
        [
            "Không liên quan: quy tắc không áp dụng cho câu hỏi.",
            "Liên quan một phần: quy tắc cùng chủ đề nhưng điều kiện áp dụng chưa khớp rõ với "
            "câu hỏi.",
            "Trả lời trực tiếp: quy tắc áp dụng trực tiếp cho câu hỏi này.",
        ],
    ),
}


class JevReranker:
    def __init__(
        self,
        client: httpx.AsyncClient | None = None,
        model: str | None = None,
        concurrency: int | None = None,
    ) -> None:
        self.client = client or httpx.AsyncClient(timeout=settings.text2sql_rerank_timeout_seconds)
        self.model = model or settings.text2sql_rerank_model
        self.concurrency = concurrency or settings.text2sql_rerank_concurrency

    async def rerank(
        self, question: str, passages: Sequence[str], subject: str = "metric"
    ) -> list[float]:
        if subject not in SUBJECTS:
            raise ValueError(f"Loại đối tượng không hợp lệ: {subject}")
        if not passages:
            return []
        if settings.openrouter_api_key is None:
            raise Text2SqlRerankUnavailableError("Cần cấu hình OPENROUTER_API_KEY để xếp hạng lại.")
        slots = asyncio.Semaphore(self.concurrency)

        async def limited(passage: str) -> float:
            async with slots:
                return await self._score(question, passage, subject)

        # Every call finishes before the first error is raised: none is left running.
        results = await asyncio.gather(*map(limited, passages), return_exceptions=True)
        for result in results:
            if isinstance(result, BaseException):
                raise result
        return results

    async def _score(self, question: str, passage: str, subject: str) -> float:
        noun, criteria = SUBJECTS[subject]
        body = {
            "model": self.model,
            "state": {"cau_hoi": question, "loai": noun, "noi_dung": passage},
            "questions": {
                QUESTION_NAME: {
                    "type": "score",
                    "instructions": INSTRUCTIONS.format(noun=noun),
                    "criteria": criteria,
                }
            },
        }
        try:
            response = await self.client.post(
                f"{settings.openrouter_base_url.rstrip('/')}/systemone",
                headers={
                    "Authorization": f"Bearer {settings.openrouter_api_key.get_secret_value()}"
                },
                json=body,
            )
            response.raise_for_status()
            answer = response.json()["answers"][QUESTION_NAME]
            if answer["type"] != "score":
                raise ValueError("answer is not a score")
            score = float(answer["score"])
            if score != score:
                raise ValueError("score is not a number")
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as error:
            raise Text2SqlRerankUnavailableError() from error
        return min(max(score / (len(criteria) - 1), 0.0), 1.0)

    async def close(self) -> None:
        await self.client.aclose()
