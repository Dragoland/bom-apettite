"""Tests de los endpoints FastAPI con TestClient."""

from __future__ import annotations

import pytest

from bomapettite.core.db import get_db_session
from bomapettite.core.models import Mesa, Pedido, Producto


@pytest.fixture()
def seeded(fresh_db):
    """Añade productos y mesas al DB limpio."""
    with get_db_session() as s:
        s.add(Mesa(numero=1, nombre="Mesa 1", activa=True))
        s.add(Mesa(numero=2, nombre="Mesa 2", activa=False))
        s.add(Producto(nombre="Ropa vieja", precio=10.0,
                       categoria="Principales", disponible=True))
        s.add(Producto(nombre="Cerveza", precio=5.0,
                       categoria="Bebidas", disponible=True))
        s.add(Producto(nombre="Agotado", precio=3.0, disponible=False))


def _ids():
    with get_db_session() as s:
        mesa_activa = s.query(Mesa).filter(Mesa.numero == 1).first().id
        mesa_inactiva = s.query(Mesa).filter(Mesa.numero == 2).first().id
        ropa = s.query(Producto).filter(Producto.nombre == "Ropa vieja").first().id
        cerveza = s.query(Producto).filter(Producto.nombre == "Cerveza").first().id
        agotado = s.query(Producto).filter(Producto.nombre == "Agotado").first().id
    return {
        "mesa_activa": mesa_activa,
        "mesa_inactiva": mesa_inactiva,
        "ropa": ropa,
        "cerveza": cerveza,
        "agotado": agotado,
    }


# ---------- Básicos ----------

def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_config(client):
    r = client.get("/api/config")
    assert r.status_code == 200
    data = r.json()
    assert "nombre_local" in data
    assert "moneda" in data
    assert data["moneda"] == "$"


def test_config_no_cache(client):
    r = client.get("/api/config")
    assert r.headers.get("cache-control", "").startswith("no-store")


def test_carta_sin_mesa(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Escanea" in r.text or "requiere" in r.text


def test_carta_con_mesa(client):
    r = client.get("/?mesa=1")
    assert r.status_code == 200
    assert "carta" in r.text.lower() or "BomApettite" in r.text


def test_carta_modo_rapido(client):
    r = client.get("/?rapido=1")
    assert r.status_code == 200
    # Sirve el mismo HTML de la carta
    assert "carta" in r.text.lower() or "BomApettite" in r.text


# ---------- Menú ----------

def test_menu_sin_productos(client, fresh_db):
    r = client.get("/api/menu")
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    assert data["menu"] == {}


def test_menu_con_productos(client, seeded):
    r = client.get("/api/menu")
    data = r.json()
    assert data["success"] is True
    assert "Principales" in data["menu"]
    assert "Bebidas" in data["menu"]
    # El agotado no aparece
    todos = [p["nombre"] for prods in data["menu"].values() for p in prods]
    assert "Agotado" not in todos


def test_menu_ordenado(client, seeded):
    r = client.get("/api/menu")
    cats = r.json()["categorias"]
    assert cats == sorted(cats)


# ---------- Mesas ----------

def test_mesas_endpoint(client, seeded):
    r = client.get("/api/mesas")
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    # "Para llevar" (numero=0) + "Mesa 1" (numero=1); Mesa 2 está inactiva
    nums = {m["numero"] for m in data["mesas"]}
    assert 0 in nums
    assert 1 in nums
    assert 2 not in nums  # inactiva


# ---------- Pedidos ----------

def test_pedido_flujo_completo(client, seeded):
    ids = _ids()
    r = client.post(f"/api/pedido/{ids['mesa_activa']}", json={
        "items": [
            {"producto_id": ids["ropa"], "cantidad": 2},
            {"producto_id": ids["cerveza"], "cantidad": 1},
        ],
        "notas": "sin cebolla",
    })
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    assert data["total"] == 25.0  # 2*10 + 1*5
    pedido_id = data["pedido_id"]

    # Estado
    r2 = client.get(f"/api/pedido/{pedido_id}")
    assert r2.status_code == 200
    assert r2.json()["estado"] == "pendiente"
    assert r2.json()["total"] == 25.0


def test_pedido_producto_no_disponible(client, seeded):
    ids = _ids()
    r = client.post(f"/api/pedido/{ids['mesa_activa']}", json={
        "items": [{"producto_id": ids["agotado"], "cantidad": 1}],
    })
    assert r.status_code == 400
    # No se creó pedido parcial
    with get_db_session() as s:
        assert s.query(Pedido).count() == 0


def test_pedido_parcial_no_persiste(client, seeded):
    """BUG B2: si un producto falla, no debe crearse el pedido con los otros."""
    ids = _ids()
    r = client.post(f"/api/pedido/{ids['mesa_activa']}", json={
        "items": [
            {"producto_id": ids["ropa"], "cantidad": 1},
            {"producto_id": ids["agotado"], "cantidad": 1},
            {"producto_id": ids["cerveza"], "cantidad": 1},
        ],
    })
    assert r.status_code == 400
    with get_db_session() as s:
        assert s.query(Pedido).count() == 0


def test_pedido_cantidad_invalida(client, seeded):
    ids = _ids()
    for cantidad in (0, -1, 100):
        r = client.post(f"/api/pedido/{ids['mesa_activa']}", json={
            "items": [{"producto_id": ids["ropa"], "cantidad": cantidad}],
        })
        assert r.status_code == 422, f"cantidad={cantidad}"


def test_pedido_mesa_inexistente(client, seeded):
    ids = _ids()
    r = client.post("/api/pedido/9999", json={
        "items": [{"producto_id": ids["ropa"], "cantidad": 1}],
    })
    assert r.status_code == 404


def test_pedido_mesa_inactiva(client, seeded):
    ids = _ids()
    r = client.post(f"/api/pedido/{ids['mesa_inactiva']}", json={
        "items": [{"producto_id": ids["ropa"], "cantidad": 1}],
    })
    assert r.status_code == 400


def test_pedido_vacio(client, seeded):
    ids = _ids()
    r = client.post(f"/api/pedido/{ids['mesa_activa']}", json={"items": []})
    assert r.status_code == 422


def test_pedido_producto_inexistente(client, seeded):
    ids = _ids()
    r = client.post(f"/api/pedido/{ids['mesa_activa']}", json={
        "items": [{"producto_id": 99999, "cantidad": 1}],
    })
    assert r.status_code == 400


def test_pedido_estado_inexistente(client, seeded):
    r = client.get("/api/pedido/9999")
    assert r.status_code == 404