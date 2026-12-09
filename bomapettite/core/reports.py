"""Exportación de reportes: Excel (multi-hoja), CSV y JSON + datos del dashboard."""

from __future__ import annotations

import csv
import json
import logging
from datetime import date, datetime, time
from typing import Any, Union

from sqlalchemy import func
from sqlalchemy.orm import joinedload, selectinload

from bomapettite.config import Paths
from bomapettite.core.db import get_db_session
from bomapettite.core.models import DetallePedido, Pedido, Producto

log = logging.getLogger(__name__)

Periodo = tuple[Union[date, datetime], Union[date, datetime]]


def _normalizar(desde, hasta) -> tuple[datetime, datetime]:
    """Acepta date o datetime. Normaliza a [inicio_día, fin_día]."""
    d = desde if isinstance(desde, datetime) else datetime.combine(desde, time.min)
    h = hasta if isinstance(hasta, datetime) else datetime.combine(hasta, time.max)
    return d, h


def pedidos_periodo(periodo: Periodo) -> list[Pedido]:
    """Devuelve pedidos del período con relaciones precargadas.

    FIX: `resumen`, `exportar_json`, `exportar_csv`, `exportar_excel` y las
    funciones del dashboard llaman `p.to_dict()` o `p.mesa.nombre` FUERA del
    `with`. Sin eager loading, el context manager cierra la sesión y acceder
    a `p.mesa` / `p.detalles` / `d.producto` lanza DetachedInstanceError.
    """
    ini, fin = _normalizar(*periodo)
    with get_db_session() as s:
        return (
            s.query(Pedido)
            .options(
                joinedload(Pedido.mesa),
                selectinload(Pedido.detalles).joinedload(DetallePedido.producto),
            )
            .filter(
                Pedido.fecha_hora >= ini,
                Pedido.fecha_hora <= fin,
                Pedido.estado != "cancelado",
            )
            .order_by(Pedido.fecha_hora)
            .all()
        )


def resumen(periodo: Periodo) -> dict[str, Any]:
    pedidos = pedidos_periodo(periodo)
    total = round(sum(p.total for p in pedidos), 2)
    return {
        "pedidos": len(pedidos),
        "ingresos": total,
        "ticket_promedio": round(total / len(pedidos), 2) if pedidos else 0.0,
        "por_estado": {
            e: sum(1 for p in pedidos if p.estado == e) for e in Pedido.ESTADOS
        },
    }


def top_productos(periodo: Periodo, limite: int = 10) -> list[dict[str, Any]]:
    ini, fin = _normalizar(*periodo)
    with get_db_session() as s:
        rows = (
            s.query(
                Producto.nombre,
                func.sum(DetallePedido.cantidad).label("cantidad"),
                func.sum(
                    DetallePedido.cantidad * DetallePedido.precio_unitario
                ).label("ingresos"),
            )
            .join(DetallePedido, DetallePedido.producto_id == Producto.id)
            .join(Pedido, Pedido.id == DetallePedido.pedido_id)
            .filter(
                Pedido.fecha_hora >= ini,
                Pedido.fecha_hora <= fin,
                Pedido.estado != "cancelado",
            )
            .group_by(Producto.id)
            .order_by(func.sum(DetallePedido.cantidad).desc())
            .limit(limite)
            .all()
        )
    return [
        {
            "producto": n,
            "cantidad": int(c or 0),
            "ingresos": round(float(i or 0), 2),
        }
        for n, c, i in rows
    ]


def exportar_json(periodo: Periodo) -> Path:
    pedidos = pedidos_periodo(periodo)
    data = {
        "generado": datetime.now().isoformat(timespec="seconds"),
        "periodo": {"desde": _iso(periodo[0]), "hasta": _iso(periodo[1])},
        "resumen": resumen(periodo),
        "productos_top": top_productos(periodo),
        "pedidos": [p.to_dict() for p in pedidos],
    }
    Paths.ensure()
    ruta = Paths.EXPORTS / f"reporte_{datetime.now():%Y%m%d_%H%M%S}.json"
    ruta.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return ruta


def exportar_csv(periodo: Periodo) -> Path:
    pedidos = pedidos_periodo(periodo)
    Paths.ensure()
    ruta = Paths.EXPORTS / f"reporte_{datetime.now():%Y%m%d_%H%M%S}.csv"
    with open(ruta, "w", newline="", encoding="utf-8") as fh:
        wcsv = csv.writer(fh)
        wcsv.writerow(["id", "mesa", "fecha_hora", "estado", "total", "notas"])
        for p in pedidos:
            wcsv.writerow([
                p.id,
                p.mesa.nombre if p.mesa else "",
                p.fecha_hora,
                p.estado,
                p.total,
                p.notas or "",
            ])
    return ruta


def exportar_excel(periodo: Periodo) -> Path:
    """Excel multi-hoja. Requiere `openpyxl`."""
    try:
        from openpyxl import Workbook
    except ImportError as exc:
        raise RuntimeError(
            "Falta 'openpyxl' para exportar a Excel (pip install openpyxl)"
        ) from exc

    pedidos = pedidos_periodo(periodo)
    wb = Workbook()

    ws = wb.active
    ws.title = "Resumen"
    for k, v in resumen(periodo).items():
        ws.append([k, str(v)])
    ws.column_dimensions["A"].width = 20
    ws.column_dimensions["B"].width = 30

    ws2 = wb.create_sheet("Pedidos")
    ws2.append(["id", "mesa", "fecha_hora", "estado", "total"])
    for p in pedidos:
        ws2.append([
            p.id,
            p.mesa.nombre if p.mesa else "",
            p.fecha_hora.strftime("%d/%m/%Y %H:%M"),
            p.estado,
            p.total,
        ])

    ws3 = wb.create_sheet("Productos")
    ws3.append(["producto", "cantidad", "ingresos"])
    for row in top_productos(periodo):
        ws3.append([row["producto"], row["cantidad"], row["ingresos"]])

    Paths.ensure()
    ruta = Paths.EXPORTS / f"reporte_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
    wb.save(ruta)
    return ruta


def _iso(v) -> str:
    return v.isoformat(timespec="seconds") if isinstance(v, datetime) else v.isoformat()


# =====================================================================
#  Funciones para el Dashboard
# =====================================================================

def ventas_por_hora(periodo: Periodo) -> dict[int, float]:
    """Total de ventas por hora del día (0-23)."""
    pedidos = pedidos_periodo(periodo)
    out: dict[int, float] = {h: 0.0 for h in range(24)}
    for p in pedidos:
        if p.estado == "cancelado":
            continue
        out[p.fecha_hora.hour] += p.total
    return {h: round(v, 2) for h, v in out.items()}


def ventas_por_categoria(periodo: Periodo) -> dict[str, float]:
    """Total de ventas por categoría de producto."""
    ini, fin = _normalizar(*periodo)
    with get_db_session() as s:
        rows = (
            s.query(
                Producto.categoria,
                func.sum(
                    DetallePedido.cantidad * DetallePedido.precio_unitario
                ),
            )
            .join(DetallePedido, DetallePedido.producto_id == Producto.id)
            .join(Pedido, Pedido.id == DetallePedido.pedido_id)
            .filter(
                Pedido.fecha_hora >= ini,
                Pedido.fecha_hora <= fin,
                Pedido.estado != "cancelado",
            )
            .group_by(Producto.categoria)
            .all()
        )
    return {
        (cat or "General"): round(float(total or 0), 2) for cat, total in rows
    }


def kpis_dashboard(periodo: Periodo) -> dict[str, Any]:
    """KPIs listos para pintar en las tarjetas del dashboard."""
    r = resumen(periodo)
    top = top_productos(periodo, limite=1)
    return {
        "ingresos": r["ingresos"],
        "pedidos": r["pedidos"],
        "ticket_promedio": r["ticket_promedio"],
        "top_producto": top[0]["producto"] if top else "—",
        "top_cantidad": top[0]["cantidad"] if top else 0,
    }
