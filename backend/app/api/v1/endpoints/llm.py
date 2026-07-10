from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.deps import get_current_user
from app.core.exceptions import bad_request
from app.llm.errors import LLMProviderError
from app.llm.service import llm_service
from app.models.user import User
from app.schemas.llm import LLMTestResponse

router = APIRouter(prefix="/llm", tags=["llm"])


@router.post("/test", response_model=LLMTestResponse)
def test_llm_connection(
    current_user: Annotated[User, Depends(get_current_user)],
) -> LLMTestResponse:
    try:
        result = llm_service.test_connection()
        return LLMTestResponse.model_validate(result)
    except LLMProviderError as exc:
        raise bad_request(exc.user_message) from exc
