from pydantic import BaseModel, ConfigDict, EmailStr, Field
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,  # image_path -> imagePath
        populate_by_name=True,  # still accept snake_case names too
        from_attributes=True,  # keep ORM support
    )


class UserBase(CamelModel):
    user_name: str = Field(min_length=3, max_length=200)

    email: EmailStr = Field(max_length=120)
    role: str = Field(default="User", max_length=100)


class UserCreate(UserBase):
    password: str = Field(min_length=8)


class UserResponse(UserBase):
    id: int
    status: str


class LogiRequest(CamelModel):
    email: EmailStr = Field(max_length=120)
    password: str = Field(min_length=8)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str
