from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class AuthenticatedUser(BaseModel):
    id: UUID
    email: str | None = None
    user_metadata: dict[str, Any] = Field(default_factory=dict)
