# Project Context (give this file to any new Claude Code session)

## Purpose / how to work with me
- I am **learning FastAPI** as interview/job preparation. I previously built the same kind of backend with **Node APIs**; now I'm re-doing it in FastAPI and integrating it with my existing React frontend.
- I write the APIs myself. Claude should **explain the "why"** (what a FastAPI/SQLAlchemy/Pydantic concept does, and the common mistake), keep changes small, and not rewrite large parts of the code unprompted.
- When I paste an error, find the root cause in my code first and explain it briefly, then fix it.
- Working on Windows (PowerShell / Git Bash), VS Code. Python venv lives at `server/virtualenv` (ignore it when searching).

## Progress
- [x] User / auth APIs: register, login (OAuth2 password form -> JWT), get current user (`/auth/...`)
- [ ] **Category APIs (in progress, current focus)**
- [ ] Products, cart, orders, etc. (not started)

## Repo layout
```
ecommerce-t1-fastapi-fs/
├── PROJECT_CONTEXT.md        <- this file
├── client/                   React 19 + Vite frontend (see client/FRONTEND_CONTEXT.md)
└── server/                   FastAPI backend
    ├── main.py               app, CORS (*), lifespan (create_all tables), routers
    ├── .env                  DB_USER_NAME, DB_PASSWORD, SECRET_KEY, ... (never commit / never paste)
    ├── config/db.py          async engine, AsyncSessionLocal, get_db dependency, Base
    ├── config/settings.py    pydantic-settings `settings` (reads .env)
    ├── modals/               SQLAlchemy models (folder is spelled "modals" - keep it)
    ├── schemas/              Pydantic schemas (CamelModel base -> camelCase JSON for the frontend)
    ├── routes/               APIRouters (user.py, category_routes.py)
    ├── helpers/auth.py       password hashing (pwdlib), JWT create/verify, get_current_user, CurrentUser
    ├── helpers/error_handlers.py
    ├── enums/common_enums.py ProductStatus (active / inactive)
    └── controllers/          empty for now
```

## Backend stack
- FastAPI, **async SQLAlchemy 2.0** (`Mapped` / `mapped_column`), **PostgreSQL via asyncpg** (db name `ecommmerce`, 3 m's, localhost:5432)
- Pydantic v2 + pydantic-settings, PyJWT, pwdlib
- Routers mounted in `main.py`: `/auth` (user.py), `/category` (category_routes.py)
- Run from `server/`: `uvicorn main:app --reload` (imports are relative to `server/`, e.g. `from config.db import get_db`)

## Conventions used so far
- DB session via `db: Annotated[AsyncSession, Depends(get_db)]`
- Queries use `select(...)` with `await db.execute(...)`, then `.scalars().first()/.all()`
- Response schemas extend `CamelModel` (`alias_generator=to_camel`, `populate_by_name`, `from_attributes`) so JSON keys are camelCase for the React app
- Auth: `OAuth2PasswordBearer(tokenUrl="/auth/login")`; JWT payload has `sub` (user id) and `role` (lowercased); the frontend reads `role` from the token to redirect
- Use `response_model=` (a Pydantic model) - NOT `response_class=` (that takes a Response class like JSONResponse)

## Frontend (client/)
- React 19, Vite, React Router, TanStack Query, Ant Design, SCSS modules, Axios
- `client/src/api/axiosClient.js`: base URL `VITE_API_BASE_URL` or `http://127.0.0.1:8000`, attaches `Bearer` token, clears token on 401
- Admin category pages: `client/src/pages/admin/categories/` (`index.jsx`, `NewCategory.jsx`)
- More detail: `client/FRONTEND_CONTEXT.md`

## Current task: Category APIs
Schema (`schemas/category_schema.py`): `name`, `description`, `slug`, `images: list[str]`, `status: ProductStatus`.

Done (as of 2026-11-24): model fixed (Base, id, mapped_column, created_at/updated_at, server defaults), schemas CategoryBase/Create/Update/Response, routes mounted at `/categories` (path `""`, no trailing slash): list, get by id, create, update (PATCH), delete (204). Frontend list page and edit-form load updated for the FastAPI response shape.

## Pending list (deferred on purpose)
- [x] Test the full flow in the browser (list, create, edit, delete) - verified working by the user.
- [ ] Admin-only check on category create/update/delete - do it when the authorization middleware concept is added (currently anyone can call them).
- [ ] Category delete when products exist (cascade vs block on foreign key) - handle in the products phase.
- [ ] Duplicate slug returns a 500 (unique constraint) - return 409 with a message.
- [ ] Frontend: show FastAPI 422 errors (`detail` is an array) instead of rendering it directly.
- [ ] Get category by slug (optional, for the storefront).
- [ ] Alembic migrations instead of drop table + create_all.
