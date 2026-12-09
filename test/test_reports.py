"""Tests de la agregación y exportación de reportes."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest

from bomapettite.core import reports
from bomapettite.core.db import get_db_session
from bomapettite.core.models import DetallePedido, Mesa, Pedido, Producto


@pytest.fixture()
def datos_ejemplo(fresh_db):
    """3 pedidos: hoy (2), ayer (1). Productos: 2 categorías."""
    with get_db_session() as s:
        m = Mesa(numero=1, nombre="M1")
        s.add(m)
        p1 = Producto(nombre="P1", precio=10.0, categoria="Comida")
        p2 = Producto(nombre="P2", precio=5.0, categoria="Bebida")
        s.add_all([p1, p2])
        s.flush()

        ahora = datetime.now()
        for dias_atras, cant_p1, cant_p2 in [(0, 2, 1), (0, 1, 0), (1, 3, 2)]:
            pedido = Pedido(
                mesa_id=m.id,
                fecha_hora=ahora - timedelta(days=dias_atras, hours=1),
                estado="entregado",
            )
            s.add(pedido)
            s.flush()
            if cant_p1:
                s.add(DetallePedido(
                    pedido_id=pedido.id, producto_id=p1.id,
                    cantidad=cant_p1, precio_unitario=10.0,
                ))
            if cant_p2:
                s.add(DetallePedido(
                    pedido_id=pedido.id, producto_id=p2.id,
                    cantidad=cant_p2, precio_unitario=5.0,
                ))
            s.flush()
            pedido.calcular_total()


# ---------- _normalizar ----------

def test_normalizar_date():
    d1, d2 = reports._normalizar(date(2026, 1, 1), date(2026, 1, 31))
    assert isinstance(d1, datetime) and isinstance(d2, datetime)
    assert d1.hour == 0 and d1.minute == 0
    assert d2.hour == 23 and d2.minute == 59


def test_normalizar_datetime():
    d1, d2 = reports._normalizar(
        datetime(2026, 1, 1, 10), datetime(2026, 1, 31, 20)
    )
    assert d1 == datetime(2026, 1, 1, 10)
    assert d2 == datetime(2026, 1, 31, 20)


# ---------- resumen ----------

def test_resumen_vacio(fresh_db):
    hoy = date.today()
    r = reports.resumen((hoy - timedelta(days=365), hoy))
    assert r["pedidos"] == 0
    assert r["ingresos"] == 0.0
    assert r["ticket_promedio"] == 0.0


def test_resumen_con_datos(datos_ejemplo):
    hoy = date.today()
    r = reports.resumen((hoy, hoy))
    assert r["pedidos"] == 2
    # hoy: (2*10+1*5) + (1*10) = 25 + 10 = 35
    assert r["ingresos"] == 35.0
    assert r["ticket_promedio"] == 17.5


# ---------- top productos ----------

def test_top_productos(datos_ejemplo):
    hoy = date.today()
    top = reports.top_productos((hoy, hoy))
    assert len(top) >= 1
    # P1: 2+1=3 unidades hoy
    p1 = next((t for t in top if t["producto"] == "P1"), None)
    assert p1 is not None
    assert p1["cantidad"] == 3
    assert p1["ingresos"] == 30.0


# ---------- ventas_por_hora ----------

def test_ventas_por_hora_24_buckets(datos_ejemplo):
    hoy = date.today()
    d = reports.ventas_por_hora((hoy, hoy))
    assert len(d) == 24
    assert all(h in d for h in range(24))
    assert sum(d.values()) == 35.0


# ---------- ventas_por_categoria ----------

def test_ventas_por_categoria(datos_ejemplo):
    hoy = date.today()
    d = reports.ventas_por_categoria((hoy, hoy))
    assert "Comida" in d
    assert "Bebida" in d
    assert d["Comida"] == 30.0  # 3*10
    assert d["Bebida"] == 5.0    # 1*5


# ---------- kpis_dashboard ----------

def test_kpis_dashboard(datos_ejemplo):
    hoy = date.today()
    k = reports.kpis_dashboard((hoy, hoy))
    assert k["ingresos"] == 35.0
    assert k["pedidos"] == 2
    assert k["top_producto"] == "P1"
    assert k["top_cantidad"] == 3


# ---------- exportación ----------

def test_exportar_json(datos_ejemplo, data_dir):
    hoy = date.today()
    ruta = reports.exportar_json((hoy, hoy))
    assert ruta.exists()
    contenido = ruta.read_text(encoding="utf-8")
    assert "P1" in contenido
    assert "resumen" in contenido


def test_exportar_csv(datos_ejemplo, data_dir):
    hoy = date.today()
    ruta = reports.exportar_csv((hoy, hoy))
    assert ruta.exists()
    lineas = ruta.read_text(encoding="utf-8").splitlines()
    assert lineas[0] == "id,mesa,fecha_hora,estado,total,notas"
    assert len(lineas) >= 2


def test_exportar_excel_si_openpyxl(datos_ejemplo, data_dir):
    pytest.importorskip("openpyxl")
    hoy = date.today()
    ruta = reports.exportar_excel((hoy, hoy))
    assert ruta.exists()
    assert ruta.suffix == ".xlsx"