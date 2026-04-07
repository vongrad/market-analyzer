import logging

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from core.config import settings

logger = logging.getLogger(__name__)

_connect_args = {"check_same_thread": False} if "sqlite" in settings.database_url else {}

engine = create_engine(settings.database_url, connect_args=_connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def init_db() -> None:
    """Create all tables that do not yet exist.

    All model modules must be imported here so SQLAlchemy registers them
    against Base before create_all is called.
    """
    import models.earnings   # noqa: F401
    import models.sentiment  # noqa: F401
    import models.signal     # noqa: F401
    import models.stock      # noqa: F401
    import models.watchlist  # noqa: F401

    Base.metadata.create_all(bind=engine)
    logger.info("Database initialized.")
