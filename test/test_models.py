"""Tests de los modelos ORM."""

from __future__ import annotations

from bomapettite.core.db import get_db_session
from bomapettite.core.models import DetallePedido, Mesa, Pedido, Producto


def test_calcular_total(fresh_db):
    with get_db_session() as s:
        m = Mesa(numero=1, nombre="M1")
        s.add(m)
        p1 = Producto(nombre="P1", precio=10.0)
        p2 = Producto(nombre="P2", precio=5.5)
        s.add_all([p1, p2])
        s.flush()

        pedido = Pedido(mesa_id=m.id)
        s.add(pedido)
        s.flush()
        s.add_all([
            DetallePedido(
                pedido_id=pedido.id, producto_id=p1.id,
                cantidad=2, precio_unitario=10.0,
            ),
            DetallePedido(
                pedido_id=pedido.id, producto_id=p2.id,
                cantidad=3, precio_unitario=5.5,
            ),
        ])
        s.flush()
        total = pedido.calcular_total()
        # 2*10 + 3*5.5 = 20 + 16.5 = 36.5
        assert total == 36.5


def test_cascade_delete_mesa(fresh_db):
    with get_db_session() as s:
        m = Mesa(numero=1, nombre="M1")
        p = Producto(nombre="P", precio=10.0)
        s.add_all([m, p])
        s.flush()

        pedido = Pedido(mesa_id=m.id)
        s.add(pedido)
        s.flush()
        s.add(DetallePedido(
            pedido_id=pedido.id, producto_id=p.id,
            cantidad=1, precio_unitario=10.0,
        ))
        mesa_id = m.id

    with get_db_session() as s:
        s.delete(s.get(Mesa, mesa_id))

    with get_db_session() as s:
        assert s.query(Pedido).count() == 0
        assert s.query(DetallePedido).count() == 0


def test_producto_to_dict_path_windows():
    p = Producto(nombre="T", precio=5.0, imagen_path="C:\\Users\\x\\photo.jpg")
    d = p.to_dict()
    assert d["imagen"] == "/images/photo.jpg"


def test_producto_to_dict_path_unix():
    p = Producto(nombre="T", precio=5.0, imagen_path="/home/x/photo.png")
    d = p.to_dict()
    assert d["imagen"] == "/images/photo.png"


def test_producto_to_dict_sin_imagen():
    p = Producto(nombre="T", precio=5.0)
    assert p.to_dict()["imagen"] is None


def test_mesa_to_dict(fresh_db):
    with get_db_session() as s:
        m = Mesa(numero=1, nombre="Terraza", activa=True)
        s.add(m)
        s.flush()
        d = m.to_dict()
        assert d["numero"] == 1
        assert d["nombre"] == "Terraza"
        assert d["activa"] is True


def test_init_db_crea_para_llevar(fresh_db):
    with get_db_session() as s:
        para_llevar = s.query(Mesa).filter(Mesa.numero == 0).first()
        assert para_llevar is not None
        assert para_llevar.nombre == "Para llevar"


def test_init_db_idempotente(fresh_db):
    from bomapettite.core.db import init_db
    with get_db_session() as s:
        antes = s.query(Mesa).filter(Mesa.numero == 0).count()
    init_db()
    with get_db_session() as s:
        despues = s.query(Mesa).filter(Mesa.numero == 0).count()
    assert antes == despues == 1