import os
import sqlalchemy as sa
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()
__factory = None


def global_init(db_file):
    global __factory
    if __factory is not None:
        return

    db_dir = os.path.dirname(db_file)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    conn_str = f"sqlite:///{db_file}"
    engine = sa.create_engine(conn_str, echo=False)

    @sa.event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        dbapi_connection.execute("PRAGMA foreign_keys = ON")

    __factory = sessionmaker(bind=engine)

    from . import __all_models  # noqa: F401
    Base.metadata.create_all(engine)


def create_session():
    if __factory is None:
        raise RuntimeError("База данных не инициализирована. Вызовите global_init().")
    return __factory()
