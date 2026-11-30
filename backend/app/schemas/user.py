from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    username: str
    email: str
    password: str
    invite_code: str | None = Field(default=None, alias="inviteCode")


class UserResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int
    username: str
    email: str
    cet_level: str | None = Field(default=None, serialization_alias="cetLevel")


class LevelRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    cet_level: str = Field(alias="cetLevel")


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
