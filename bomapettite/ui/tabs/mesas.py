"""Gestión de mesas y códigos QR (lista vertical scrollable, QR sin compresión)."""

from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QMessageBox, QPushButton, QScrollArea,
    QSizePolicy, QVBoxLayout, QWidget,
)

from bomapettite.config import Paths, Settings, detect_local_ip
from bomapettite.core.db import get_db_session
from bomapettite.core.models import Mesa, Pedido
from bomapettite.core.qr import generar_qr_mesa, url_carta
from bomapettite.ui import icons
from bomapettite.ui.dialogs.mesa_dialog import MesaDialog
from bomapettite.ui.dialogs.qr_viewer import QrViewerDialog

log = logging.getLogger(__name__)

_QR_BOX = 160
_CARD_MIN_HEIGHT = 200


class MesasTab(QWidget):
    mensaje = Signal(str)

    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self.settings = settings
        self._build_ui()
        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.timeout.connect(self.refrescar)
        self.refrescar()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        top = QHBoxLayout()
        titulo = QLabel("Mesas y códigos QR")
        titulo.setObjectName("section-title")
        top.addWidget(titulo)
        top.addStretch(1)

        btn_qr_rapido = QPushButton("  QR Para llevar")
        btn_qr_rapido.setIcon(icons.icon("qr", "#37a9e4"))
        btn_qr_rapido.setToolTip("Código QR para pedidos sin mesa física")
        btn_qr_rapido.clicked.connect(self._mostrar_qr_rapido)
        top.addWidget(btn_qr_rapido)

        btn_nueva = QPushButton("  Nueva mesa")
        btn_nueva.setObjectName("primary")
        btn_nueva.setIcon(icons.icon("add", "#06121b"))
        btn_nueva.clicked.connect(self.nueva_mesa)
        top.addWidget(btn_nueva)
        layout.addLayout(top)

        self._area = QScrollArea()
        self._area.setWidgetResizable(True)
        self._area.setFrameShape(QFrame.Shape.NoFrame)
        self._area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._contenido = QWidget()
        self._col = QVBoxLayout(self._contenido)
        self._col.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._col.setSpacing(12)
        self._col.setContentsMargins(0, 0, 0, 0)
        self._area.setWidget(self._contenido)
        layout.addWidget(self._area, 1)

    def actualizar_settings(self, settings: Settings) -> None:
        self.settings = settings
        self.refrescar()

    def listar(self) -> list[Mesa]:
        with get_db_session() as s:
            return s.query(Mesa).order_by(Mesa.numero).all()

    def refrescar(self) -> None:
        while self._col.count():
            item = self._col.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()

        mesas = self.listar()
        if not mesas:
            self._col.addWidget(self._empty_state())
            return

        for m in mesas:
            self._col.addWidget(self._tarjeta(m))

    def _empty_state(self) -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        v = QVBoxLayout(card)
        v.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.setContentsMargins(40, 60, 40, 60)
        ic = QLabel()
        ic.setPixmap(icons.pixmap("tables", "#353542", 64))
        ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(ic)
        titulo_v = QLabel("Aún no hay mesas")
        titulo_v.setObjectName("title")
        titulo_v.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(titulo_v)
        txt = QLabel("Crea la primera mesa para generar su QR.")
        txt.setObjectName("muted")
        txt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(txt)
        return card

    def _tarjeta(self, m: Mesa) -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        card.setMinimumHeight(_CARD_MIN_HEIGHT)
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        row = QHBoxLayout(card)
        row.setContentsMargins(16, 14, 16, 14)
        row.setSpacing(16)

        qr_box = QLabel()
        qr_box.setFixedSize(_QR_BOX, _QR_BOX)
        qr_box.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        qr_box.setAlignment(Qt.AlignmentFlag.AlignCenter)

        if m.qr_path and Path(m.qr_path).exists():
            pix = QPixmap(m.qr_path).scaled(
                _QR_BOX - 10, _QR_BOX - 10,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            qr_box.setPixmap(pix)
            qr_box.setStyleSheet(
                "background: white; border-radius: 8px; padding: 5px;"
            )
        else:
            qr_box.setPixmap(icons.pixmap("qr", "#353542", 64))
            qr_box.setStyleSheet(
                "background: #0f141b; border: 1px dashed #223044; "
                "border-radius: 8px;"
            )
        row.addWidget(qr_box, 0, Qt.AlignmentFlag.AlignTop)

        col = QVBoxLayout()
        col.setSpacing(8)

        head = QHBoxLayout()
        titulo = QLabel(f"Mesa {m.numero} — {m.nombre}")
        titulo.setObjectName("section-title")
        head.addWidget(titulo)
        head.addStretch(1)

        estado = QLabel("ACTIVA" if m.activa else "INACTIVA")
        estado.setObjectName("estado")
        estado.setProperty("estado", "listo" if m.activa else "cancelado")
        estado.style().unpolish(estado)
        estado.style().polish(estado)
        head.addWidget(estado)
        col.addLayout(head)

        url_actual = url_carta(detect_local_ip(), self.settings.puerto, m.id)
        info = QLabel(f"URL: {url_actual}")
        info.setObjectName("muted")
        info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        col.addWidget(info)

        col.addStretch(1)

        botones = QHBoxLayout()
        btn_qr = QPushButton("  Ver QR")
        btn_qr.setIcon(icons.icon("qr", "#06121b"))
        btn_qr.setObjectName("primary")
        btn_qr.setMinimumHeight(38)
        btn_qr.clicked.connect(lambda _c=False, mesa=m: self.ver_qr(mesa))

        btn_editar = QPushButton("  Editar")
        btn_editar.setIcon(icons.icon("edit", "#37a9e4"))
        btn_editar.setMinimumHeight(38)
        btn_editar.clicked.connect(lambda _c=False, mesa=m: self.editar(mesa))

        btn_borrar = QPushButton("  Eliminar")
        btn_borrar.setIcon(icons.icon("delete", "#c25a5a"))
        btn_borrar.setObjectName("danger")
        btn_borrar.setMinimumHeight(38)
        btn_borrar.clicked.connect(lambda _c=False, mesa=m: self.eliminar(mesa))

        botones.addWidget(btn_qr)
        botones.addWidget(btn_editar)
        botones.addWidget(btn_borrar)
        botones.addStretch(1)
        col.addLayout(botones)

        row.addLayout(col, 1)
        return card

    # ---------- CRUD ----------

    def nueva_mesa(self) -> None:
        dlg = MesaDialog(parent=self)
        if not dlg.exec():
            return
        datos = dlg.datos()
        if datos["numero"] == 0:
            QMessageBox.warning(
                self, "Mesas",
                "El número 0 está reservado para 'Para llevar'.",
            )
            return

        try:
            with get_db_session() as s:
                if s.query(Mesa).filter(Mesa.numero == datos["numero"]).first():
                    QMessageBox.warning(
                        self, "Mesas", f"Ya existe la mesa {datos['numero']}.",
                    )
                    return
                s.add(Mesa(**datos))
        except Exception as exc:
            log.exception("No se pudo crear la mesa")
            QMessageBox.critical(
                self, "Error al crear la mesa",
                f"No se pudo crear la mesa:\n\n{exc}",
            )
            return

        self.mensaje.emit(f"Mesa {datos['numero']} creada")
        self.refrescar()

    def editar(self, mesa: Mesa) -> None:
        numero_previo = mesa.numero
        nombre_previo = mesa.nombre
        mesa_id = mesa.id

        dlg = MesaDialog(mesa, self)
        if not dlg.exec():
            return
        datos = dlg.datos()

        # FIX 1: bloquear edición estructural de la mesa virtual "Para llevar".
        # Si se le cambia el número, deja de ser virtual y rompe el flujo
        # de "?rapido=1" que busca `Mesa.numero == 0`.
        if numero_previo == 0 and datos["numero"] != 0:
            QMessageBox.warning(
                self, "Mesas",
                "La mesa 'Para llevar' no puede cambiar de número. "
                "Puedes cambiar el nombre y el estado.",
            )
            return

        # FIX 2: validar duplicado ANTES de tocar la DB.
        # Sin esto, un UPDATE con `numero` repetido lanza IntegrityError
        # no capturado (bug reportado) y la UI queda sin feedback.
        if datos["numero"] != numero_previo:
            try:
                with get_db_session() as s:
                    existente = (
                        s.query(Mesa)
                        .filter(
                            Mesa.numero == datos["numero"],
                            Mesa.id != mesa_id,
                        )
                        .first()
                    )
                    if existente is not None:
                        nombre_ex = existente.nombre
                if existente is not None:
                    QMessageBox.warning(
                        self, "Mesas",
                        f"Ya existe una mesa con el número "
                        f"{datos['numero']} ({nombre_ex}).",
                    )
                    return
            except Exception as exc:
                log.exception("Error validando duplicado")
                QMessageBox.critical(
                    self, "Error",
                    f"No se pudo verificar el número de mesa:\n\n{exc}",
                )
                return

        cambio_qr = (
            datos["numero"] != numero_previo
            or datos["nombre"] != nombre_previo
        )

        # FIX 3: capturar cualquier IntegrityError/error de commit y mostrar
        # QMessageBox en vez de dejar que el traceback muera en el log.
        try:
            with get_db_session() as s:
                m = s.get(Mesa, mesa_id)
                if m is None:
                    QMessageBox.warning(
                        self, "Mesas",
                        "La mesa ya no existe. Refresca la lista.",
                    )
                    return
                for k, v in datos.items():
                    setattr(m, k, v)
        except Exception as exc:
            log.exception("No se pudo actualizar la mesa %s", mesa_id)
            QMessageBox.critical(
                self, "Error al guardar la mesa",
                f"No se pudo actualizar la mesa:\n\n{exc}\n\n"
                f"El cambio no se guardó.",
            )
            self.refrescar()
            return

        # FIX 4: el QR solo se regenera si el commit anterior fue exitoso.
        # Antes estaba fuera del try, así que un update fallido podía dejar
        # un PNG con nombre nuevo apuntando a una mesa que no existe.
        if cambio_qr:
            try:
                ip = detect_local_ip()
                url = url_carta(ip, self.settings.puerto, mesa_id)
                ruta = generar_qr_mesa(datos["numero"], url, nombre=datos["nombre"])
                with get_db_session() as s:
                    m = s.get(Mesa, mesa_id)
                    if m is not None:
                        m.qr_path = str(ruta)
                if datos["numero"] != numero_previo:
                    old_qr = Paths.QR / f"mesa_{numero_previo:03d}.png"
                    old_qr.unlink(missing_ok=True)
            except Exception as exc:
                log.warning("No se pudo regenerar el QR: %s", exc)
                QMessageBox.warning(
                    self, "QR",
                    f"La mesa se guardó, pero no se pudo regenerar el QR:\n\n"
                    f"{exc}\n\n"
                    f"Puedes regenerarlo a mano desde 'Ver QR'.",
                )

        self.mensaje.emit(f"Mesa {datos['numero']} actualizada")
        self.refrescar()

    def eliminar(self, mesa: Mesa) -> None:
        if mesa.numero == 0:
            QMessageBox.warning(
                self, "Eliminar",
                "No puedes eliminar la mesa 'Para llevar'.",
            )
            return

        try:
            with get_db_session() as s:
                activos = (
                    s.query(Pedido)
                    .filter(
                        Pedido.mesa_id == mesa.id,
                        Pedido.estado.in_(["pendiente", "preparando", "listo"]),
                    )
                    .count()
                )
            if activos:
                QMessageBox.warning(
                    self, "Eliminar",
                    f"La mesa tiene {activos} pedido(s) activo(s).",
                )
                return
        except Exception as exc:
            log.exception("Error verificando pedidos activos")
            QMessageBox.critical(
                self, "Error",
                f"No se pudo verificar la mesa:\n\n{exc}",
            )
            return

        resp = QMessageBox.question(
            self, "Eliminar", f"¿Eliminar la mesa {mesa.numero}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resp != QMessageBox.StandardButton.Yes:
            return

        qr_a_borrar: Path | None = None
        try:
            with get_db_session() as s:
                m = s.get(Mesa, mesa.id)
                if m is not None:
                    if m.qr_path:
                        qr_a_borrar = Path(m.qr_path)
                    s.delete(m)
        except Exception as exc:
            log.exception("No se pudo eliminar la mesa %s", mesa.id)
            QMessageBox.critical(
                self, "Error al eliminar",
                f"No se pudo eliminar la mesa:\n\n{exc}",
            )
            return

        if qr_a_borrar:
            qr_a_borrar.unlink(missing_ok=True)

        self.mensaje.emit(f"Mesa {mesa.numero} eliminada")
        self.refrescar()

    def ver_qr(self, mesa: Mesa) -> None:
        ventana = self.window()
        ip = getattr(ventana, "ip_local", detect_local_ip())
        QrViewerDialog(
            mesa.numero, mesa.id, ip, self.settings.puerto,
            nombre=mesa.nombre, parent=self,
        ).exec()

    def _mostrar_qr_rapido(self) -> None:
        with get_db_session() as s:
            mesa = s.query(Mesa).filter(Mesa.numero == 0).first()
            if mesa is None:
                QMessageBox.warning(
                    self, "Para llevar",
                    "No existe la mesa 'Para llevar'. Reinicia la app para crearla.",
                )
                return
            mesa_id, numero, nombre = mesa.id, mesa.numero, mesa.nombre

        ventana = self.window()
        ip = getattr(ventana, "ip_local", detect_local_ip())
        url = f"http://{ip}:{self.settings.puerto}/?rapido=1"
        QrViewerDialog(
            numero, mesa_id, ip, self.settings.puerto,
            nombre=nombre, parent=self, url_override=url,
        ).exec()
