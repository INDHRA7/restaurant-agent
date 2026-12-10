
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from sqlalchemy.engine import make_url

from langgraph.checkpoint.postgres import PostgresSaver

from backend.app.core.config import settings


_pool: ConnectionPool | None = None
_checkpointer: PostgresSaver | None = None


def init_checkpointer() -> PostgresSaver:
    global _pool, _checkpointer

    if _checkpointer is not None:
        return _checkpointer


    database_url = make_url(settings.database_url)

    if database_url.get_backend_name() != "postgresql":
        raise ValueError("PostgreSQL database is required.")

    conninfo = database_url.set(
        drivername="postgresql"
    ).render_as_string(hide_password=False)


    _pool = ConnectionPool(
        conninfo=conninfo,
        min_size=1,
        max_size=5,
        kwargs={
            "autocommit": True,
            "row_factory": dict_row,
            "prepare_threshold": None,
        },
        open=False,
    )

    try:
        _pool.open(wait=True)


        _checkpointer = PostgresSaver(_pool)

        _checkpointer.setup()

        return _checkpointer

    except Exception:
        _pool.close()
        _pool = None
        _checkpointer = None
        raise


def get_checkpointer() -> PostgresSaver:
    if _checkpointer is None:
        raise RuntimeError(
            "Checkpointer is not initialized."
        )

    return _checkpointer


def close_checkpointer() -> None:
    global _pool, _checkpointer

    if _pool is not None:
        _pool.close()

    _pool = None
    _checkpointer = None
