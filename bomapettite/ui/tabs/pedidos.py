"""Monitor de pedidos en tiempo real. Tarjetas grandes, estado visual claro."""

from __future__ import annotations

import logging
from datetime import datetime

from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QMessageBox, QPushButton, QScrollArea,
    QVBoxLayout, QWidget,
)
from sqlalchemy.orm import joinedload, selectinload

from bomapettite.config import ESTADO_SIGUIENTE, Settings
from bomapettite.core import escpos
from bomapettite.core.db import get_db_session
from bomapettite.core.models import DetallePedido, Pedido
from bomapettite.core.tickets import guardar_ticket, ticket_cliente, ticket_cocina
from bomapettite.ui import icons
from bomapettite.ui.dialogs.pago_dialog import PagoDialog

log = logging.getLogger(__name__)

_ESTADO_META = {
    "pendiente": {
        "color": "#d4a574",
        "bg": "rgba(212, 165, 116, 0.12)",
        "icon": "hourglass",
        "label": "PENDIENTE",
    },
    "preparando": {
        "color": "#37a9e4",
        "bg": "rgba(55, 169, 228, 0.12)",
        "icon": "chef",
        "label": "PREPARANDO",
    },
    "listo": {
        "color": "#7fae87",
        "bg": "rgba(127, 174, 135, 0.12)",
        "icon": "check",
        "label": "LISTO",
    },
    "entregado": {
        "color": "#7b8a9d",
        "bg": "rgba(123, 138, 157, 0.10)",
        "icon": "check-double",
        "label": "ENTREGADO",
    },
    "cancelado": {
        "color": "#c25a5a",
        "bg": "rgba(194, 90, 90, 0.12)",
        "icon": "cancel",
        "label": "CANCELADO",
    },
}

_SIGUIENTE_COLOR = {
    "preparando": "#d4a574",
    "listo": "#7fae87",
    "entregado": "#37a9e4",
}


class PedidosTab(QWidget):
    nuevo_pedido = Signal(int, str)
    mensaje = Signal(str)

    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self.settings = settings
        self._vistos: set[int] = set()
        self._inicializado = False

        self._build_ui()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refrescar)
        self._timer.start(settings.intervalo_pedidos * 1000)

        self._refrescar_inicial()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        top = QHBoxLayout()
        titulo = QLabel("Pedidos en tiempo real")
        titulo.setObjectName("section-title")
        self._contador = QLabel()
        self._contador.setObjectName("muted")
        top.addWidget(titulo)
        top.addWidget(self._contador)
        top.addStretch(1)
        btn_refrescar = QPushButton("  Refrescar")
        btn_refrescar.setIcon(icons.icon("refresh", "#37a9e4"))
        btn_refrescar.clicked.connect(self.refrescar)
        top.addWidget(btn_refrescar)
        layout.addLayout(top)

        self._area = QScrollArea()
        self._area.setWidgetResizable(True)
        self._contenido = QWidget()
        self._grid = QVBoxLayout(self._contenido)
        self._grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._grid.setSpacing(12)
        self._area.setWidget(self._contenido)
        layout.addWidget(self._area, 1)

    def actualizar_settings(self, settings: Settings) -> None:
        intervalo_cambio = settings.intervalo_pedidos != self.settings.intervalo_pedidos
        self.settings = settings
        if intervalo_cambio and self._timer.isActive():
            self._timer.stop()
            self._timer.start(settings.intervalo_pedidos * 1000)

    def contar_pendientes(self) -> int:
        try:
            with get_db_session() as s:
                return (
                    s.query(Pedido)
                    .filter(Pedido.estado.in_(["pendiente", "preparando", "listo"]))
                    .count()
                )
        except Exception as exc:
            log.error("contar_pendientes: %s", exc)
            return 0

    def pedidos_activos(self) -> list[Pedido]:
        with get_db_session() as s:
            return (
                s.query(Pedido)
                .options(
                    joinedload(Pedido.mesa),
                    selectinload(Pedido.detalles).joinedload(DetallePedido.producto),
                )
                .filter(Pedido.estado.in_(["pendiente", "preparando", "listo"]))
                .order_by(Pedido.fecha_hora)
                .all()
            )

    def _refrescar_inicial(self) -> None:
        try:
            pedidos = self.pedidos_activos()
        except Exception as exc:
            log.error("refrescar inicial: %s", exc)
            return
        self._vistos = {p.id for p in pedidos}
        self._inicializado = True
        self._render(pedidos)

    def refrescar(self) -> None:
        try:
            pedidos = self.pedidos_activos()
        except Exception as exc:
            log.error("refrescar: %s", exc)
            return

        for p in pedidos:
            if p.id not in self._vistos:
                self._vistos.add(p.id)
                if self._inicializado:
                    self.nuevo_pedido.emit(p.id, p.mesa.nombre if p.mesa else "")
                    if self.settings.auto_imprimir_cocina:
                        QTimer.singleShot(
                            500, lambda pid=p.id: self.imprimir_ticket(pid, "cocina")
                        )

        for pid in list(self._vistos):
            if all(p.id != pid for p in pedidos):
                self._vistos.discard(pid)

        self._render(pedidos)

    def _render(self, pedidos: list[Pedido]) -> None:
        self._contador.setText(
            f"{len(pedidos)} activos · actualizado {datetime.now():%H:%M:%S}"
        )
        while self._grid.count():
            item = self._grid.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()

        if not pedidos:
            self._grid.addWidget(self._empty_state())
            return

        for p in pedidos:
            self._grid.addWidget(self._tarjeta_pedido(p))

    def _empty_state(self) -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        v = QVBoxLayout(card)
        v.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.setContentsMargins(40, 80, 40, 80)
        v.setSpacing(12)

        ic = QLabel()
        ic.setPixmap(icons.pixmap("empty-inbox", "#353542", 72))
        ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(ic)

        titulo = QLabel("Sin pedidos activos")
        titulo.setObjectName("section-title")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(titulo)

        sub = QLabel(
            "Los nuevos pedidos aparecerán aquí automáticamente "
            "con notificación sonora."
        )
        sub.setObjectName("muted")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setWordWrap(True)
        v.addWidget(sub)

        return card

    def _tarjeta_pedido(self, p: Pedido) -> QFrame:
        meta = _ESTADO_META.get(p.estado, _ESTADO_META["pendiente"])

        card = QFrame()
        card.setObjectName("card")
        col = QVBoxLayout(card)
        col.setContentsMargins(18, 16, 18, 16)
        col.setSpacing(12)

        # HEADER: badge de estado grande + total
        header = QHBoxLayout()
        header.setSpacing(12)

        badge = QFrame()
        badge.setStyleSheet(
            f"QFrame {{ background-color: {meta['bg']}; "
            f"border: 1px solid {meta['color']}; border-radius: 8px; }}"
        )
        badge_row = QHBoxLayout(badge)
        badge_row.setContentsMargins(10, 6, 14, 6)
        badge_row.setSpacing(8)
        ic = QLabel()
        ic.setPixmap(icons.pixmap(meta["icon"], meta["color"], 18))
        ic.setFixedSize(18, 18)
        badge_row.addWidget(ic)
        lbl_estado = QLabel(meta["label"])
        lbl_estado.setStyleSheet(
            f"color: {meta['color']}; font-weight: 800; font-size: 12px; "
            "letter-spacing: .08em;"
        )
        badge_row.addWidget(lbl_estado)
        header.addWidget(badge)

        header.addStretch(1)

        total_box = QVBoxLayout()
        total_box.setSpacing(0)
        total_lbl = QLabel("TOTAL")
        total_lbl.setStyleSheet(
            "color: #5f5d68; font-size: 10px; font-weight: 700; letter-spacing: .1em;"
        )
        total_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
        total_box.addWidget(total_lbl)
        total_val = QLabel(f"{self.settings.moneda}{p.total:.2f}")
        total_val.setStyleSheet(
            "color: #37a9e4; font-weight: 800; font-size: 20px;"
        )
        total_val.setAlignment(Qt.AlignmentFlag.AlignRight)
        total_box.addWidget(total_val)
        header.addLayout(total_box)

        col.addLayout(header)

        # SUBHEADER: mesa + tiempo
        subhead = QHBoxLayout()
        mesa_lbl = QLabel(f"#{p.id}  ·  {p.mesa.nombre if p.mesa else '—'}")
        mesa_lbl.setStyleSheet(
            "font-weight: 700; font-size: 16px; color: #ece7df;"
        )
        subhead.addWidget(mesa_lbl)

        ahora = datetime.now()
        delta = ahora - p.fecha_hora
        minutos = int(delta.total_seconds() // 60)
        if minutos < 1:
            hace = "ahora mismo"
        elif minutos < 60:
            hace = f"hace {minutos} min"
        else:
            horas = minutos // 60
            hace = f"hace {horas} h {minutos % 60} min"

        tiempo_icon = QLabel()
        tiempo_icon.setPixmap(icons.pixmap("clock", "#7b8a9d", 14))
        tiempo_icon.setFixedSize(14, 14)
        tiempo_lbl = QLabel(hace)
        tiempo_lbl.setStyleSheet("color: #7b8a9d; font-size: 12px;")

        subhead.addSpacing(12)
        subhead.addWidget(tiempo_icon)
        subhead.addWidget(tiempo_lbl)
        subhead.addStretch(1)
        col.addLayout(subhead)

        # ITEMS
        items_box = QFrame()
        items_box.setStyleSheet(
            "QFrame { background: #0f141b; border-radius: 8px; "
            "border: 1px solid #1b2636; }"
        )
        items_layout = QVBoxLayout(items_box)
        items_layout.setContentsMargins(12, 10, 12, 10)
        items_layout.setSpacing(6)

        for d in p.detalles:
            nombre = d.producto.nombre if d.producto else f"#{d.producto_id}"
            row_item = QHBoxLayout()
            cant = QLabel(f"{d.cantidad}×")
            cant.setStyleSheet(
                "color: #37a9e4; font-weight: 800; font-size: 14px; min-width: 28px;"
            )
            row_item.addWidget(cant)
            nombre_lbl = QLabel(nombre)
            nombre_lbl.setStyleSheet("color: #d9e2ec; font-size: 14px;")
            nombre_lbl.setWordWrap(True)
            row_item.addWidget(nombre_lbl, 1)
            sub = QLabel(f"{self.settings.moneda}{d.subtotal():.2f}")
            sub.setStyleSheet("color: #7b8a9d; font-size: 13px;")
            row_item.addWidget(sub)
            items_layout.addLayout(row_item)

        col.addWidget(items_box)

        # NOTAS
        if p.notas:
            notas_box = QFrame()
            notas_box.setStyleSheet(
                "QFrame { background: rgba(212, 165, 116, 0.08); "
                "border-left: 3px solid #d4a574; border-radius: 6px; }"
            )
            nb = QHBoxLayout(notas_box)
            nb.setContentsMargins(12, 8, 12, 8)
            nb.setSpacing(8)
            ic_n = QLabel()
            ic_n.setPixmap(icons.pixmap("notes", "#d4a574", 16))
            ic_n.setFixedSize(16, 16)
            nb.addWidget(ic_n)
            lbl_n = QLabel(p.notas)
            lbl_n.setStyleSheet("color: #e5d5b0; font-size: 13px; font-style: italic;")
            lbl_n.setWordWrap(True)
            nb.addWidget(lbl_n, 1)
            col.addWidget(notas_box)

        # BOTÓN PRINCIPAL
        if p.estado in ESTADO_SIGUIENTE:
            siguiente = ESTADO_SIGUIENTE[p.estado]
            color_destino = _SIGUIENTE_COLOR.get(siguiente, "#37a9e4")
            btn_avanzar = QPushButton(f"  Avanzar a {siguiente.capitalize()}")
            btn_avanzar.setObjectName("big-action")
            btn_avanzar.setIcon(icons.icon("arrow-right", "#ffffff"))
            btn_avanzar.setIconSize(QSize(18, 18))
            btn_avanzar.setMinimumHeight(48)
            btn_avanzar.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_avanzar.setStyleSheet(f"""
                QPushButton {{
                    background-color: {color_destino};
                    color: #ffffff;
                    border: none;
                    border-radius: 8px;
                    padding: 12px 20px;
                    font-size: 14px;
                    font-weight: 700;
                    text-align: center;
                }}
                QPushButton:hover {{
                    background-color: {color_destino};
                }}
                QPushButton:pressed {{
                    background-color: {color_destino};
                }}
            """)
            btn_avanzar.clicked.connect(
                lambda _c=False, pid=p.id, e=siguiente: self.cambiar_estado(pid, e)
            )
            col.addWidget(btn_avanzar)

        # BOTONES SECUNDARIOS
        sec = QHBoxLayout()
        sec.setSpacing(8)

        btn_ticket = QPushButton("  Cocina")
        btn_ticket.setIcon(icons.icon("print", "#b4c2d3"))
        btn_ticket.setMinimumHeight(34)
        btn_ticket.clicked.connect(
            lambda _c=False, pid=p.id: self.imprimir_ticket(pid, "cocina")
        )
        sec.addWidget(btn_ticket)

        mesa_nombre = p.mesa.nombre if p.mesa else ""
        btn_pago = QPushButton("  Cobrar")
        btn_pago.setIcon(icons.icon("money", "#7fae87"))
        btn_pago.setMinimumHeight(34)
        btn_pago.clicked.connect(
            lambda _c=False, pid=p.id, tot=p.total, m=mesa_nombre:
            self.cobrar(pid, tot, m)
        )
        sec.addWidget(btn_pago)

        btn_cancelar = QPushButton("  Cancelar")
        btn_cancelar.setIcon(icons.icon("cancel", "#c25a5a"))
        btn_cancelar.setMinimumHeight(34)
        btn_cancelar.setObjectName("danger")
        btn_cancelar.clicked.connect(
            lambda _c=False, pid=p.id: self.cancelar(pid)
        )
        sec.addWidget(btn_cancelar)

        sec.addStretch(1)
        col.addLayout(sec)

        return card

    def cambiar_estado(self, pedido_id: int, estado: str) -> None:
        with get_db_session() as s:
            pedido = s.get(Pedido, pedido_id)
            if pedido is not None:
                pedido.estado = estado
        self.refrescar()
        if estado == "entregado" and self.settings.auto_imprimir_cliente:
            QTimer.singleShot(
                500, lambda pid=pedido_id: self.imprimir_ticket(pid, "cliente")
            )

    def cancelar(self, pedido_id: int) -> None:
        resp = QMessageBox.question(
            self, "Cancelar pedido", f"¿Cancelar el pedido #{pedido_id}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resp == QMessageBox.StandardButton.Yes:
            self.cambiar_estado(pedido_id, "cancelado")

    def imprimir_ticket(self, pedido_id: int, tipo: str) -> None:
        with get_db_session() as s:
            pedido = s.get(
                Pedido, pedido_id,
                options=[
                    joinedload(Pedido.mesa),
                    selectinload(Pedido.detalles).joinedload(DetallePedido.producto),
                ],
            )
            if pedido is None:
                return
            contenido = (
                ticket_cocina(pedido) if tipo == "cocina"
                else ticket_cliente(pedido, self.settings.moneda, self.settings.impuesto)
            )

        ruta = guardar_ticket(f"pedido_{pedido_id}_{tipo}", contenido)

        cfg = escpos.PrinterConfig.from_settings(self.settings)
        if cfg.tipo == "ninguna":
            self.mensaje.emit(f"Ticket guardado en {ruta.name} (sin impresora)")
            return

        ok, msg = escpos.imprimir(cfg, contenido)
        if ok:
            self.mensaje.emit(f"Ticket #{pedido_id} impreso ({tipo})")
        else:
            QMessageBox.warning(
                self, "Impresión falló",
                f"No se pudo imprimir el ticket:\n\n{msg}\n\n"
                f"El ticket quedó guardado en:\n{ruta}",
            )

    def cobrar(self, pedido_id: int, total: float, mesa: str) -> None:
        dlg = PagoDialog(pedido_id, total, self.settings.moneda, mesa, self)
        if dlg.exec():
            self.cambiar_estado(pedido_id, "entregado")
            self.mensaje.emit(f"Pago registrado: {self.settings.moneda}{total:.2f}")
