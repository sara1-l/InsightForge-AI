import json
import re
from typing import Protocol, TypeVar

from pydantic import BaseModel

from app.llm.types import LLMResponse

T = TypeVar("T", bound=BaseModel)


class LLMProvider(Protocol):
    provider_name: str
    model_name: str

    def generate_response(self, system_prompt: str, user_prompt: str) -> LLMResponse: ...

    def generate_structured_response(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
    ) -> T: ...


def parse_json_response(raw: str, response_model: type[T]) -> T:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return response_model.model_validate(json.loads(text))
