from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from config.db import get_db
from enums.common_enums import ProductStatus
from helpers.auth import CurrentUser
from modals.category import Category
from modals.products import Product
from schemas.products import CreateProduct, ProductResponse, ProductUpdate

router = APIRouter()


async def fetch_product(db: AsyncSession, product_id: int) -> Product | None:
    # populate_existing makes sure we get fresh column values and a fresh category
    # (the session may still hold stale copies after an update)
    result = await db.execute(
        select(Product)
        .where(Product.id == product_id)
        .options(selectinload(Product.category))
        .execution_options(populate_existing=True)
    )
    return result.scalars().first()


@router.get(
    "",
    response_model=list[ProductResponse],
    status_code=status.HTTP_200_OK,
)
async def get_products(db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(Product).options(selectinload(Product.category)))

    return result.scalars().all()


@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_products(
    product_data: CreateProduct, db: Annotated[AsyncSession, Depends(get_db)]
):
    # a missing category would otherwise surface as a 500 foreign key error
    category = await db.get(Category, product_data.category_id)
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category not found"
        )

    new_product = Product(**product_data.model_dump())
    db.add(new_product)

    try:
        await db.commit()
    except IntegrityError:
        # unique constraint on slug (the SKU is generated, so it is not the cause)
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A product with this slug already exists",
        )

    # load the relationship explicitly; lazy loading would raise MissingGreenlet in async
    await db.refresh(new_product, attribute_names=["category"])
    return new_product


# NOTE: this must be declared BEFORE "/{product_id}", otherwise FastAPI matches
# "search" as a product_id and returns a 422 (routes are matched in order).
@router.get(
    "/search",
    response_model=list[ProductResponse],
    status_code=status.HTTP_200_OK,
)
async def search_products(
    db: Annotated[AsyncSession, Depends(get_db)],
    q: str | None = None,
    category_id: int | None = None,
    min_price: Annotated[Decimal | None, Query(ge=0)] = None,
    max_price: Annotated[Decimal | None, Query(ge=0)] = None,
    availability: Literal["all", "in-stock", "out-of-stock"] = "all",
    sort: Literal["featured", "price-low", "price-high", "name"] = "featured",
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=50)] = 8,
):
    stmt = select(Product).options(selectinload(Product.category))

    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Product.name.ilike(pattern),
                Product.description.ilike(pattern),
                Product.sku.ilike(pattern),
            )
        )
    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)
    if min_price is not None:
        stmt = stmt.where(Product.price >= min_price)
    if max_price is not None:
        stmt = stmt.where(Product.price <= max_price)

    if availability == "in-stock":
        stmt = stmt.where(Product.stock > 0, Product.status == ProductStatus.ACTIVE)
    elif availability == "out-of-stock":
        stmt = stmt.where(
            or_(Product.stock <= 0, Product.status == ProductStatus.INACTIVE)
        )

    order_by = {
        "price-low": Product.price.asc(),
        "price-high": Product.price.desc(),
        "name": Product.name.asc(),
        "featured": Product.created_at.desc(),
    }[sort]
    # id is a tie-breaker so skip/limit pages never overlap or repeat rows
    stmt = stmt.order_by(order_by, Product.id.desc()).offset(skip).limit(limit)

    result = await db.execute(stmt)
    return result.scalars().all()


@router.get(
    "/{product_id}",
    response_model=ProductResponse,
    status_code=status.HTTP_200_OK,
)
async def get_product(product_id: int, db: Annotated[AsyncSession, Depends(get_db)]):
    product = await fetch_product(db, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
        )
    return product


@router.patch(
    "/{product_id}",
    response_model=ProductResponse,
    status_code=status.HTTP_200_OK,
)
async def update_product(
    product_id: int,
    payload: ProductUpdate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    product = await fetch_product(db, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
        )

    changes = payload.model_dump(exclude_unset=True)

    if "category_id" in changes and not await db.get(Category, changes["category_id"]):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category not found"
        )

    for field, value in changes.items():
        setattr(product, field, value)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A product with this slug already exists",
        )

    # re-fetch so updated_at and the category (if category_id changed) are fresh
    return await fetch_product(db, product_id)


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_product(product_id: int, db: Annotated[AsyncSession, Depends(get_db)]):
    product = await db.get(Product, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
        )

    await db.delete(product)
    await db.commit()
