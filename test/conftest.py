"""Fixtures compartidos. Aísla datos de usuario en un directorio temporal."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

# CRÍTICO: esta variable se lee en _app_dir() de config.py en el momento
# de la importación. Debe estar seteada ANTES de importar bomapettite.
_TMP_DIR = tempfile.mkdtemp(prefix="bomapettite-test-")
os.environ["BOMAPETTITE_DATA_DIR"] = _TMP_DIR

import pytest  # noqa: E402


@pytest.fixture(scope="session")
def data_dir() -> Path:
    """Carpeta de datos aislada (temporal) para toda la sesión de tests."""
    return Path(_TMP_DIR)


@pytest.fixture()
def fresh_db(data_dir):
    """Crea todas las tablas desde cero. Borra cualquier estado previo."""
    from bomapettite.core.db import Base, engine, init_db

    Base.metadata.drop_all(bind=engine)
    init_db()
    yield


@pytest.fixture()
def settings():
    """Settings con default values (no carga archivo)."""
    from bomapettite.config import Settings

    return Settings()


@pytest.fixture()
def client(fresh_db, settings):
    """TestClient con DB limpia y Settings inyectado."""
    from fastapi.testclient import TestClient

    from bomapettite.core.server.app import create_app

    app = create_app(lambda: settings)
    with TestClient(app) as c:
        yield c