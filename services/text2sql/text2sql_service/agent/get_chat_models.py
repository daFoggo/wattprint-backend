import json
from functools import lru_cache
from typing import Any, TypeVar

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from text2sql_service.settings import OPENROUTER_PRIVACY, settings

Output = TypeVar("Output", bound=BaseModel)


@lru_cache(maxsize=1)
def get_chat_model() -> ChatOpenAI:
    extra: dict[str, Any] = {"provider": OPENROUTER_PRIVACY}
    if settings.openrouter_fallback_model:
        extra["models"] = [settings.openrouter_fallback_model]
    return ChatOpenAI(
        model=settings.openrouter_model,
        temperature=0.0,
        max_tokens=4096,
        timeout=60,
        max_retries=2,
        api_key=settings.require_openrouter_api_key(),
        base_url=settings.openrouter_base_url,
        extra_body=extra,
    )


def structured_model[Output: BaseModel](schema: type[Output]) -> Any:
    return get_chat_model().with_structured_output(schema, method="function_calling")


def build_messages(prompt: str, context: dict[str, Any]) -> list[SystemMessage | HumanMessage]:
    return [
        SystemMessage(content=prompt),
        HumanMessage(content=json.dumps(context, ensure_ascii=False, indent=2)),
    ]
