from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, StringConstraints

EmailAddress = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=3, max_length=254),
]


class LoginRequest(BaseModel):
    # Development fixtures intentionally use the reserved .test TLD. Keep
    # syntactic validation here while allowing those documented local accounts.
    email: EmailAddress
    password: str


class UserResponse(BaseModel):
    id: UUID
    name: str
    email: str | None
    role: str


class MessageResponse(BaseModel):
    message: str
