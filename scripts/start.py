"""Initialize an empty database once, then start the production ASGI server."""

from sqlalchemy import inspect
import uvicorn

from app.data.database import engine
from scripts.seed_db import seed


def ensure_seeded() -> None:
    if "members" not in inspect(engine).get_table_names():
        seed()


def main() -> None:
    ensure_seeded()
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
