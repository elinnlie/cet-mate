import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PASSWORD_MIN = 6
PASSWORD_MAX_BYTES = 72  # bcrypt 上限，超过会直接 ValueError


class UserCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    username: str = Field(max_length=50)
    email: str
    password: str
    invite_code: str | None = Field(default=None, alias="inviteCode")

    @field_validator("username")
    @classmethod
    def _check_username(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("用户名不能为空")
        return value

    @field_validator("email")
    @classmethod
    def _check_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not EMAIL_RE.match(value):
            raise ValueError("邮箱格式不正确")
        return value

    @field_validator("password")
    @classmethod
    def _check_password(cls, value: str) -> str:
        if len(value) < PASSWORD_MIN:
            raise ValueError(f"密码至少 {PASSWORD_MIN} 位")
        if len(value.encode()) > PASSWORD_MAX_BYTES:
            raise ValueError("密码太长，请控制在 24 个汉字或 72 个字符以内")
        return value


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

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("password")
    @classmethod
    def _guard_bcrypt(cls, value: str) -> str:
        # 老用户的短密码要能登录，这里只挡会让 bcrypt 抛异常的超长输入
        if len(value.encode()) > PASSWORD_MAX_BYTES:
            raise ValueError("密码太长")
        return value


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
