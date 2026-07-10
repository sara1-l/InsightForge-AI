from pydantic import BaseModel


class LLMTestResponse(BaseModel):
    provider: str
    model: str
    status: str
    message: str | None = None
