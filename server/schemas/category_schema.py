from datetime import datetime

from pydantic import Field, field_validator

from enums.common_enums import ProductStatus
from schemas.user import CamelModel


class CategoryBase(CamelModel):
    name: str = Field(min_length=3)

    description: str | None = Field(min_length=3, default=None)
    slug: str
    images: list[str] = Field(default_factory=list)
    status: ProductStatus = ProductStatus.ACTIVE


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(CamelModel):
    name: str | None = Field(default=None, min_length=3)
    description: str | None = Field(default=None, min_length=3)
    slug: str | None = None
    images: list[str] | None = None
    status: ProductStatus | None = None

    @field_validator("name", "slug", "images", "status")
    @classmethod
    def reject_null(cls, value):
        if value is None:
            raise ValueError("This field cannot be null")
        return value


class CategoryResponse(CategoryBase):
    id: int
    created_at: datetime
    updated_at: datetime
