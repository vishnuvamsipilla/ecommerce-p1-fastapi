from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from config.settings import settings

# DATABASE_URL = "postgresql+asyncpg://postgres:vamsi093@@localhost:5432/ecommmerce"

DATABASE_URL = URL.create(
    drivername="postgresql+asyncpg",
    username=settings.db_user_name,
    password=settings.db_password,
    host="localhost",
    port=5432,
    database="ecommmerce",
)

# Create async engine
engine = create_async_engine(DATABASE_URL, echo=True)

# Create async session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine, class_=AsyncSession, expire_on_commit=False
)


# Database dependency
async def get_db():
    async with AsyncSessionLocal() as db:
        yield db


# Base model
class Base(DeclarativeBase):
    pass
