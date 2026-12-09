"""Motor SQLite + sesiones con commit/rollback automáticos."""

from __future__ import annotations

import logging
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import NullPool

from bomapettite.config import Paths

log = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Base declarativa SQLAlchemy 2.0."""


engine = create_engine(
    f"sqlite:///{Paths.DB}",
    connect_args={"check_same_thread": False},
    poolclass=NullPool,
    echo=False,
)

# expire_on_commit=False: permite leer relaciones después de commit sin
# DetachedInstanceError. Requerido por `get_db_session` (commit implícito al salir).
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False,
)


@contextmanager
def get_db_session():
    """Sesión con commit automático, rollback ante error y cierre garantizado."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
        log.debug("DB commit OK")
    except Exception as exc:
        session.rollback()
        log.error("DB rollback: %s", exc)
        raise
    finally:
        session.close()


def init_db() -> None:
    """Crea las tablas si no existen. Debe importar los modelos antes."""
    from bomapettite.core import models  # noqa: F401  (registra metadatos en Base)
    log.info("Inicializando DB en %s", Paths.DB)
    Base.metadata.create_all(bind=engine)

    # Mesa virtual "Para llevar" (pedido rápido sin QR físico).
    # numero=0 la distingue de las mesas reales (>=1). La crea idempotente.
    from bomapettite.core.models import Mesa
    with get_db_session() as s:
        existente = s.query(Mesa).filter(Mesa.numero == 0).first()
        if existente is None:
            s.add(Mesa(numero=0, nombre="Para llevar", activa=True))
            log.info("Mesa virtual 'Para llevar' creada (numero=0)")
