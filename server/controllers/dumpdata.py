"""Seed categories and products (port of the Node controllers/dumpdata.js).

Run from server/ with the venv active, after `alembic upgrade head`:
    python -m controllers.dumpdata

Safe to run more than once: rows are upserted by slug (categories) and sku (products).
"""

import asyncio
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert

import modals  # noqa: F401  (registers every model so relationships resolve)
from config.db import AsyncSessionLocal, engine
from enums.common_enums import ProductStatus
from modals.category import Category
from modals.products import Product

ACTIVE = ProductStatus.ACTIVE
INACTIVE = ProductStatus.INACTIVE

categories = [
    {
        "name": "Men's Shirts",
        "description": "Formal, casual, and linen shirts for men",
        "slug": "/mens-shirts",
        "status": ACTIVE,
    },
    {
        "name": "Men's T-Shirts",
        "description": "Everyday polo and graphic t-shirts for men",
        "slug": "/mens-t-shirts",
        "status": ACTIVE,
    },
    {
        "name": "Men's Bottoms",
        "description": "Jeans and chinos for everyday wear",
        "slug": "/mens-bottoms",
        "status": ACTIVE,
    },
    {
        "name": "Men's Outerwear",
        "description": "Sweatshirts and jackets for cooler days",
        "slug": "/mens-outerwear",
        "status": ACTIVE,
    },
]

products = [
    {
        "name": "Classic Cotton Shirt",
        "description": "Comfortable regular-fit cotton shirt for men",
        "slug": "/classic-cotton-shirt",
        "category_slug": "/mens-shirts",
        "price": Decimal("29.00"),
        "stock": 120,
        "status": ACTIVE,
        "sku": "SKU-MEN-SHIRT-001",
    },
    {
        "name": "Slim Fit Formal Shirt",
        "description": "Slim fit formal shirt suitable for office wear",
        "slug": "/slim-fit-formal-shirt",
        "category_slug": "/mens-shirts",
        "price": Decimal("35.00"),
        "stock": 75,
        "status": ACTIVE,
        "sku": "SKU-MEN-SHIRT-002",
    },
    {
        "name": "Casual Denim Shirt",
        "description": "Premium denim shirt for casual occasions",
        "slug": "/casual-denim-shirt",
        "category_slug": "/mens-shirts",
        "price": Decimal("42.00"),
        "stock": 48,
        "status": ACTIVE,
        "sku": "SKU-MEN-SHIRT-003",
    },
    {
        "name": "Classic Polo T-Shirt",
        "description": "Cotton polo t-shirt with a comfortable fit",
        "slug": "/classic-polo-tshirt",
        "category_slug": "/mens-t-shirts",
        "price": Decimal("24.00"),
        "stock": 150,
        "status": ACTIVE,
        "sku": "SKU-MEN-TSHIRT-001",
    },
    {
        "name": "Oversized Graphic T-Shirt",
        "description": "Trendy oversized t-shirt with graphic print",
        "slug": "/oversized-graphic-tshirt",
        "category_slug": "/mens-t-shirts",
        "price": Decimal("27.00"),
        "stock": 90,
        "status": ACTIVE,
        "sku": "SKU-MEN-TSHIRT-002",
    },
    {
        "name": "Regular Fit Chinos",
        "description": "Comfortable cotton chinos for everyday wear",
        "slug": "/regular-fit-chinos",
        "category_slug": "/mens-bottoms",
        "price": Decimal("45.00"),
        "stock": 60,
        "status": ACTIVE,
        "sku": "SKU-MEN-CHINO-001",
    },
    {
        "name": "Slim Fit Jeans",
        "description": "Stretchable slim-fit denim jeans",
        "slug": "/slim-fit-jeans",
        "category_slug": "/mens-bottoms",
        "price": Decimal("55.00"),
        "stock": 35,
        "status": ACTIVE,
        "sku": "SKU-MEN-JEANS-001",
    },
    {
        "name": "Premium Linen Shirt",
        "description": "Breathable linen shirt designed for summer",
        "slug": "/premium-linen-shirt",
        "category_slug": "/mens-shirts",
        "price": Decimal("49.00"),
        "stock": 25,
        "status": ACTIVE,
        "sku": "SKU-MEN-SHIRT-004",
    },
    {
        "name": "Hooded Sweatshirt",
        "description": "Warm cotton-blend hooded sweatshirt",
        "slug": "/hooded-sweatshirt",
        "category_slug": "/mens-outerwear",
        "price": Decimal("60.00"),
        "stock": 15,
        "status": ACTIVE,
        "sku": "SKU-MEN-HOODIE-001",
    },
    {
        "name": "Leather Jacket",
        "description": "Premium casual leather jacket",
        "slug": "/leather-jacket",
        "category_slug": "/mens-outerwear",
        "price": Decimal("150.00"),
        "stock": 8,
        "status": ACTIVE,
        "sku": "SKU-MEN-JACKET-001",
    },
    {
        "name": "Classic White Shirt",
        "description": "Essential white shirt for formal and casual wear",
        "slug": "/classic-white-shirt",
        "category_slug": "/mens-shirts",
        "price": Decimal("32.00"),
        "stock": 0,
        "status": ACTIVE,
        "sku": "SKU-MEN-SHIRT-005",
    },
    {
        "name": "Old Style Shirt",
        "description": "Discontinued mens shirt",
        "slug": "/old-style-shirt",
        "category_slug": "/mens-shirts",
        "price": Decimal("20.00"),
        "stock": 5,
        "status": INACTIVE,
        "sku": "SKU-MEN-SHIRT-006",
    },
]


async def seed_products() -> None:
    # begin() opens a transaction: commit on success, rollback if anything raises
    async with AsyncSessionLocal.begin() as session:
        category_ids: dict[str, int] = {}

        for category in categories:
            values = {**category, "images": []}
            stmt = insert(Category).values(**values)
            stmt = stmt.on_conflict_do_update(
                index_elements=[Category.slug],
                # model onupdate does not fire for ON CONFLICT, so set updated_at here
                set_={
                    "name": stmt.excluded.name,
                    "description": stmt.excluded.description,
                    "images": stmt.excluded.images,
                    "status": stmt.excluded.status,
                    "updated_at": func.now(),
                },
            ).returning(Category.id, Category.slug)
            row = (await session.execute(stmt)).one()
            category_ids[row.slug] = row.id

        for product in products:
            data = {k: v for k, v in product.items() if k != "category_slug"}
            data["images"] = []
            data["category_id"] = category_ids[product["category_slug"]]

            stmt = insert(Product).values(**data)
            stmt = stmt.on_conflict_do_update(
                index_elements=[Product.sku],
                set_={
                    "name": stmt.excluded.name,
                    "description": stmt.excluded.description,
                    "slug": stmt.excluded.slug,
                    "images": stmt.excluded.images,
                    "status": stmt.excluded.status,
                    "price": stmt.excluded.price,
                    "stock": stmt.excluded.stock,
                    "category_id": stmt.excluded.category_id,
                    "updated_at": func.now(),
                },
            )
            await session.execute(stmt)

    print("Categories and products seeded successfully")


async def main() -> None:
    await seed_products()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
