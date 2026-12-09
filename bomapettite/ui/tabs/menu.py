"""Editor del menú (CRUD de productos, filas grandes, scroll exterior)."""

from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox,
    QPushButton, QScrollArea, QTableWidget, QTableWidgetItem, QVBoxLayout,
    QWidget,
)

from bomapettite.config import Settings
from bomapettite.core.db import get_db_session
from bomapettite.core.models import Producto
from bomapettite.ui import icons
from bomapettite.ui.dialogs.producto_dialog import ProductoDialog

log = logging.getLogger(__name__)

_ROW_HEIGHT = 84
_THUMB_SIZE = 68
_TABLE_MIN_HEIGHT = 300   # si la ventana se achica, aparece scroll exterior


class MenuTab(QWidget):
    COLS = ("", "Nombre", "Categoría", "Precio", "Disponible")
    mensaje = Signal(str)

    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self.settings = settings
        self._build_ui()
        self.refrescar()

    def _build_ui(self) -> None:
        # FIX: mismo patrón que Configuración → todo dentro de QScrollArea
        # para que en ventanas chicas aparezca scroll exterior y nada se aplaste.
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # ---------- Barra superior ----------
        top = QHBoxLayout()
        titulo = QLabel("Gestión del menú")
        titulo.setObjectName("section-title")
        top.addWidget(titulo)

        self._filtro = QLineEdit()
        self._filtro.setPlaceholderText("Buscar producto…")
        self._filtro.setClearButtonEnabled(True)
        self._filtro.addAction(
            icons.icon("search", "#5f5d68"),
            QLineEdit.ActionPosition.LeadingPosition,
        )
        self._filtro.textChanged.connect(self.refrescar)
        top.addWidget(self._filtro, 1)

        btn_nuevo = QPushButton("  Nuevo producto")
        btn_nuevo.setObjectName("primary")
        btn_nuevo.setIcon(icons.icon("add", "#06121b"))
        btn_nuevo.clicked.connect(self.nuevo)
        top.addWidget(btn_nuevo)
        layout.addLayout(top)

        # ---------- Tabla (mantiene su propio scroll interno de filas) ----------
        self._tabla = QTableWidget(0, len(self.COLS))
        self._tabla.setHorizontalHeaderLabels(self.COLS)
        self._tabla.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tabla.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tabla.verticalHeader().setVisible(False)
        self._tabla.verticalHeader().setDefaultSectionSize(_ROW_HEIGHT)
        self._tabla.setIconSize(QSize(_THUMB_SIZE, _THUMB_SIZE))
        self._tabla.setMinimumHeight(_TABLE_MIN_HEIGHT)

        header = self._tabla.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self._tabla.setColumnWidth(0, 88)

        self._tabla.doubleClicked.connect(lambda _i: self.editar_actual())
        layout.addWidget(self._tabla, 1)

        # ---------- Botones inferiores ----------
        botones = QHBoxLayout()
        for texto, slot, obj_name, icon_name, icon_color in (
            ("  Editar", self.editar_actual, "", "edit", "#37a9e4"),
            ("  Activar/Desactivar", self.toggle_actual, "", "view", "#37a9e4"),
            ("  Eliminar", self.eliminar_actual, "danger", "delete", "#c25a5a"),
        ):
            b = QPushButton(texto)
            b.setObjectName(obj_name)
            b.setIcon(icons.icon(icon_name, icon_color))
            b.setMinimumHeight(38)
            b.clicked.connect(slot)
            botones.addWidget(b)
        botones.addStretch(1)
        layout.addLayout(botones)

        scroll.setWidget(container)
        outer.addWidget(scroll)

    def actualizar_settings(self, settings: Settings) -> None:
        self.settings = settings
        self.refrescar()

    def listar(self) -> list[Producto]:
        with get_db_session() as s:
            return (
                s.query(Producto)
                .order_by(Producto.categoria, Producto.nombre)
                .all()
            )

    def refrescar(self) -> None:
        texto = self._filtro.text().lower().strip()
        productos = self.listar()
        if texto:
            productos = [
                p for p in productos
                if texto in p.nombre.lower()
                or texto in (p.descripcion or "").lower()
                or texto in (p.categoria or "").lower()
            ]
        self._tabla.setRowCount(len(productos))
        for fila, p in enumerate(productos):
            # Thumbnail
            img_item = QTableWidgetItem()
            if p.imagen_path and Path(p.imagen_path).exists():
                pix = QPixmap(p.imagen_path).scaled(
                    _THUMB_SIZE, _THUMB_SIZE,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                img_item.setIcon(QIcon(pix))
            else:
                img_item.setIcon(icons.icon("image", "#353542"))
            img_item.setData(Qt.ItemDataRole.UserRole, p.id)
            img_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self._tabla.setItem(fila, 0, img_item)

            # Nombre en negrita
            nombre_item = QTableWidgetItem(p.nombre)
            f = nombre_item.font()
            f.setBold(True)
            f.setPointSize(f.pointSize() + 1)
            nombre_item.setFont(f)
            self._tabla.setItem(fila, 1, nombre_item)

            # Categoría
            self._tabla.setItem(fila, 2, QTableWidgetItem(p.categoria or "General"))

            # Precio (azul Arch)
            precio_item = QTableWidgetItem(f"{self.settings.moneda}{p.precio:.2f}")
            precio_item.setForeground(QColor("#37a9e4"))
            f2 = precio_item.font()
            f2.setBold(True)
            precio_item.setFont(f2)
            self._tabla.setItem(fila, 3, precio_item)

            # Disponible (✓ / ✗)
            check = QTableWidgetItem()
            if p.disponible:
                check.setIcon(icons.icon("check", "#7fae87"))
                check.setText("Sí")
            else:
                check.setIcon(icons.icon("close", "#c25a5a"))
                check.setText("No")
            check.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self._tabla.setItem(fila, 4, check)

        self._tabla.resizeColumnToContents(2)
        self._tabla.resizeColumnToContents(3)
        self._tabla.resizeColumnToContents(4)

    def _id_seleccionado(self) -> int | None:
        fila = self._tabla.currentRow()
        if fila < 0:
            return None
        return self._tabla.item(fila, 0).data(Qt.ItemDataRole.UserRole)

    def nuevo(self) -> None:
        dlg = ProductoDialog(parent=self)
        if not dlg.exec():
            return
        datos = dlg.datos()
        with get_db_session() as s:
            if s.query(Producto).filter(Producto.nombre == datos["nombre"]).first():
                QMessageBox.warning(
                    self, "Menú",
                    f"Ya existe un producto llamado '{datos['nombre']}'.",
                )
                return
            s.add(Producto(**datos))
        self.mensaje.emit(f"Producto '{datos['nombre']}' creado")
        self.refrescar()

    def editar_actual(self) -> None:
        pid = self._id_seleccionado()
        if pid is None:
            return

        with get_db_session() as s:
            original = s.get(Producto, pid)
            if original is None:
                return
            snapshot = Producto(
                id=original.id,
                nombre=original.nombre,
                descripcion=original.descripcion,
                precio=original.precio,
                categoria=original.categoria,
                imagen_path=original.imagen_path,
                disponible=original.disponible,
            )

        dlg = ProductoDialog(snapshot, self)
        if not dlg.exec():
            return
        datos = dlg.datos()

        with get_db_session() as s:
            existe = (
                s.query(Producto)
                .filter(Producto.nombre == datos["nombre"], Producto.id != pid)
                .first()
            )
            if existe:
                QMessageBox.warning(
                    self, "Menú",
                    f"Ya existe otro producto con '{datos['nombre']}'.",
                )
                return

            producto = s.get(Producto, pid)
            if producto is None:
                return
            imagen_vieja = producto.imagen_path
            for k, v in datos.items():
                setattr(producto, k, v)
            imagen_nueva = producto.imagen_path

        if imagen_vieja and imagen_vieja != imagen_nueva:
            Path(imagen_vieja).unlink(missing_ok=True)

        self.mensaje.emit(f"Producto '{datos['nombre']}' actualizado")
        self.refrescar()

    def toggle_actual(self) -> None:
        pid = self._id_seleccionado()
        if pid is None:
            return
        with get_db_session() as s:
            producto = s.get(Producto, pid)
            if producto:
                producto.disponible = not producto.disponible
        self.refrescar()

    def eliminar_actual(self) -> None:
        pid = self._id_seleccionado()
        if pid is None:
            return
        resp = QMessageBox.question(
            self, "Eliminar", "¿Eliminar el producto seleccionado?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resp != QMessageBox.StandardButton.Yes:
            return

        imagen_a_borrar: str | None = None
        with get_db_session() as s:
            producto = s.get(Producto, pid)
            if producto:
                imagen_a_borrar = producto.imagen_path
                s.delete(producto)

        if imagen_a_borrar:
            Path(imagen_a_borrar).unlink(missing_ok=True)

        self.mensaje.emit("Producto eliminado")
        self.refrescar()
