"""Tickets de cocina, cliente y pago en texto plano (42-80mm)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from bomapettite.config import Paths

if TYPE_CHECKING:
    from bomapettite.core.models import Pedido

_ANCHO = 42


def _linea(ch: str = "-") -> str:
    return ch * _ANCHO


def _centro(texto: str) -> str:
    return texto.center(_ANCHO).rstrip()


def _fila(izq: str, der: str) -> str:
    espacios = max(1, _ANCHO - len(izq) - len(der))
    return f"{izq}{' ' * espacios}{der}"


def ticket_cocina(pedido: Pedido) -> str:
    """Ticket para cocina: sin precios, énfasis en cantidades y notas."""
    lineas = [
        _centro("*** COCINA ***"),
        _centro(f"Pedido #{pedido.id} — {pedido.mesa.nombre if pedido.mesa else ''}"),
        _linea("="),
        f"Fecha: {pedido.fecha_hora:%d/%m/%Y %H:%M}",
    ]
    for d in pedido.detalles:
        nombre = d.producto.nombre if d.producto else f"#{d.producto_id}"
        lineas.append(f"  {d.cantidad}x  {nombre}")
    if pedido.notas:
        lineas += [_linea(), f"NOTAS: {pedido.notas}"]
    lineas += [_linea("="), "", "", ""]
    return "\n".join(lineas)


def ticket_cliente(
    pedido: Pedido,
    moneda: str = "$",
    impuesto_info: float = 0.0,
) -> str:
    """Ticket para cliente.

    FIX: `pedido.total` es lo que se cobra. El impuesto se muestra como línea
    informativa (si > 0) pero NO se suma — antes el ticket cobraba más de lo
    que la caja recibía.
    """
    lineas = [
        _centro("*** COMPROBANTE DE PEDIDO ***"),
        _linea("="),
        f"Pedido: #{pedido.id}   Mesa: {pedido.mesa.nombre if pedido.mesa else '-'}",
        f"Fecha: {pedido.fecha_hora:%d/%m/%Y %H:%M}",
        _linea(),
    ]
    for d in pedido.detalles:
        nombre = d.producto.nombre if d.producto else f"#{d.producto_id}"
        lineas.append(_fila(f"{d.cantidad}x {nombre}", f"{d.subtotal():.2f}"))
    lineas.append(_linea())
    lineas.append(_fila("TOTAL", f"{moneda}{pedido.total:.2f}"))
    if impuesto_info > 0:
        lineas.append(_centro(f"(IVA {impuesto_info:.0f}% incluido si aplica)"))
    lineas += [
        _linea("="),
        _centro("¡Gracias por su visita!"),
        "", "",
    ]
    return "\n".join(lineas)


def ticket_pago(
    pedido_id: int,
    mesa: str,
    monto: float,
    recibido: float,
    cambio: float,
    moneda: str = "$",
) -> str:
    return "\n".join([
        _centro("*** TICKET DE PAGO ***"),
        _linea("="),
        f"Pedido #{pedido_id}   Mesa: {mesa}",
        f"Fecha: {datetime.now():%d/%m/%Y %H:%M}",
        _linea(),
        _fila("Total", f"{moneda}{monto:.2f}"),
        _fila("Recibido", f"{moneda}{recibido:.2f}"),
        _linea("="),
        _fila("CAMBIO", f"{moneda}{cambio:.2f}"),
        _linea("="),
        "", "",
    ])


def guardar_ticket(nombre: str, contenido: str) -> Path:
    """Persiste el ticket en assets/tickets/. `nombre` sin extensión.

    Sanitiza el nombre para evitar path traversal (`../`) si un caller
    arma el nombre con datos del usuario.
    """
    Paths.ensure()
    safe = "".join(c for c in nombre if c.isalnum() or c in "-_.").strip("._")
    if not safe:
        safe = "ticket"
    ruta = Paths.TICKETS / f"{safe}.txt"
    ruta.write_text(contenido, encoding="utf-8")
    return ruta
