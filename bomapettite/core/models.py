"""Modelos de datos: mesas, productos, pedidos y detalles."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bomapettite.config import ESTADOS_PEDIDO
from bomapettite.core.db import Base


class Mesa(Base):
    __tablename__ = "mesas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    numero: Mapped[int] = mapped_column(Integer, unique=True, nullable=False, index=True)
    nombre: Mapped[str] = mapped_column(String(50), nullable=False)
    activa: Mapped[bool] = mapped_column(Boolean, default=True)
    qr_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    pedidos: Mapped[list["Pedido"]] = relationship(
        back_populates="mesa", cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "numero": self.numero,
            "nombre": self.nombre,
            "activa": self.activa,
        }

    def __repr__(self) -> str:
        return f"<Mesa {self.numero}: {self.nombre}>"


class Producto(Base):
    __tablename__ = "productos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    descripcion: Mapped[str | None] = mapped_column(Text, nullable=True)
    precio: Mapped[float] = mapped_column(Float, nullable=False)
    categoria: Mapped[str] = mapped_column(String(50), default="General", index=True)
    imagen_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    disponible: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    def to_dict(self, moneda: str = "$") -> dict:
        # FIX: Path().name funciona en Windows (con "\\") y Unix (con "/").
        # v2 usaba `rsplit('/', 1)[-1]` que dejaba el path completo en Windows.
        imagen_url = (
            f"/images/{Path(self.imagen_path).name}" if self.imagen_path else None
        )
        return {
            "id": self.id,
            "nombre": self.nombre,
            "descripcion": self.descripcion or "",
            "precio": self.precio,
            "categoria": self.categoria or "General",
            "imagen": imagen_url,
            "disponible": self.disponible,
            "moneda": moneda,
        }


class Pedido(Base):
    __tablename__ = "pedidos"
    ESTADOS = list(ESTADOS_PEDIDO)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    mesa_id: Mapped[int] = mapped_column(ForeignKey("mesas.id"), nullable=False, index=True)
    fecha_hora: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, index=True
    )
    estado: Mapped[str] = mapped_column(String(20), default="pendiente", index=True)
    total: Mapped[float] = mapped_column(Float, default=0.0)
    notas: Mapped[str | None] = mapped_column(Text, nullable=True)

    mesa: Mapped[Mesa] = relationship(back_populates="pedidos")
    detalles: Mapped[list["DetallePedido"]] = relationship(
        back_populates="pedido",
        cascade="all, delete-orphan",
        order_by="DetallePedido.id",
    )

    def calcular_total(self) -> float:
        self.total = round(sum(d.cantidad * d.precio_unitario for d in self.detalles), 2)
        return self.total

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "mesa_id": self.mesa_id,
            "mesa": self.mesa.nombre if self.mesa else "",
            "fecha_hora": self.fecha_hora.isoformat(timespec="seconds"),
            "estado": self.estado,
            "total": self.total,
            "notas": self.notas or "",
            "items": [d.to_dict() for d in self.detalles],
        }


class DetallePedido(Base):
    __tablename__ = "detalles_pedido"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pedido_id: Mapped[int] = mapped_column(
        ForeignKey("pedidos.id"), nullable=False, index=True
    )
    producto_id: Mapped[int] = mapped_column(
        ForeignKey("productos.id"), nullable=False, index=True
    )
    cantidad: Mapped[int] = mapped_column(Integer, default=1)
    precio_unitario: Mapped[float] = mapped_column(Float, nullable=False)

    pedido: Mapped[Pedido] = relationship(back_populates="detalles")
    producto: Mapped[Producto] = relationship()

    def subtotal(self) -> float:
        return round(self.cantidad * self.precio_unitario, 2)

    def to_dict(self) -> dict:
        return {
            "producto": self.producto.nombre if self.producto else f"#{self.producto_id}",
            "cantidad": self.cantidad,
            "precio_unitario": self.precio_unitario,
            "subtotal": self.subtotal(),
        }
