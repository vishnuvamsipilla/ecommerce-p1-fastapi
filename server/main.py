from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.db import Base, engine
from helpers.error_handlers import register_error_handlers
from routes import category_routes, products, user


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Startup

    yield
    # Shutdown
    await engine.dispose()


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_error_handlers(app)

app.include_router(user.user_router, prefix="/auth", tags=["auth"])
app.include_router(category_routes.router, prefix="/categories", tags=["category"])
app.include_router(products.router, prefix="/products", tags=["products"])


@app.get("/")
def read_root():
    return {"message": "Hello, World! vishnu"}
