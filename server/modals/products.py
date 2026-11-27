import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    ARRAY,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy import Enum as SQLAlchemyEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from config.db import Base
from enums.common_enums import ProductStatus

if TYPE_CHECKING:
    from modals.category import Category


def generate_sku() -> str:
    return f"SKU-{uuid.uuid4().hex[:12].upper()}"


class Product(Base):
    __tablename__ = "products"

    # check contrations are used to add additinal validation , whic are not predefined
    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_products_price_non_negative"),
        CheckConstraint("stock >= 0", name="ck_products_stock_non_negative"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(
        String,
    )
    slug: Mapped[str] = mapped_column(String, unique=True)

    images: Mapped[list[str]] = mapped_column(
        ARRAY(String), server_default="{}", nullable=False
    )
    status: Mapped[str] = mapped_column(
        SQLAlchemyEnum(ProductStatus),
        server_default=ProductStatus.ACTIVE.name,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    stock: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    sku: Mapped[str] = mapped_column(
        String(120), unique=True, nullable=False, default=generate_sku
    )

    # CASCADE: deleting a category also deletes its products (done by Postgres)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("category.id", ondelete="CASCADE"), index=True
    )
    # one-way relationship; load it only where needed with selectinload(Product.category)
    category: Mapped["Category"] = relationship()
