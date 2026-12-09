"""Alta y edición de productos del menú."""

from __future__ import annotations

import shutil
import time
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox,
    QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
    QPushButton, QTextEdit, QVBoxLayout,
)

from bomapettite.config import Paths
from bomapettite.core.models import Producto


class ProductoDialog(QDialog):
    def __init__(self, producto: Producto | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Nuevo producto" if producto is None else "Editar producto")
        self._imagen: str | None = producto.imagen_path if producto else None
        self._imagen_temp: str | None = None

        form = QFormLayout(self)
        self.nombre = QLineEdit(producto.nombre if producto else "")
        self.nombre.setPlaceholderText("Ej: Ropa vieja")
        self.descripcion = QTextEdit(producto.descripcion if producto else "")
        self.descripcion.setMaximumHeight(70)
        self.precio = QDoubleSpinBox()
        self.precio.setRange(0, 999999)
        self.precio.setDecimals(2)
        self.precio.setValue(producto.precio if producto else 0.0)
        self.categoria = QComboBox()
        self.categoria.setEditable(True)
        self.categoria.setPlaceholderText("Ej: Principales")
        if producto and producto.categoria:
            self.categoria.setCurrentText(producto.categoria)
        self.disponible = QCheckBox("Disponible")
        self.disponible.setChecked(producto.disponible if producto else True)

        # Preview de la imagen
        self._img_preview = QLabel()
        self._img_preview.setFixedSize(140, 140)
        self._img_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._lbl_img = QLabel(
            Path(self._imagen).name if self._imagen else "Sin imagen"
        )
        self._lbl_img.setObjectName("muted")
        btn_img = QPushButton("Elegir imagen…")
        btn_img.clicked.connect(self._elegir_imagen)
        col_img = QVBoxLayout()
        col_img.addWidget(self._lbl_img)
        col_img.addWidget(btn_img)
        col_img.addStretch(1)
        fila_img = QHBoxLayout()
        fila_img.addWidget(self._img_preview)
        fila_img.addLayout(col_img, 1)

        form.addRow("Nombre", self.nombre)
        form.addRow("Descripción", self.descripcion)
        form.addRow("Precio", self.precio)
        form.addRow("Categoría", self.categoria)
        form.addRow("Imagen", fila_img)
        form.addRow("", self.disponible)

        botones = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        botones.button(QDialogButtonBox.StandardButton.Ok).setObjectName("primary")
        botones.accepted.connect(self._validar)
        botones.rejected.connect(self.reject)
        form.addRow(botones)

        self._actualizar_preview()

    def _actualizar_preview(self) -> None:
        ruta = self._imagen_temp or self._imagen
        if ruta and Path(ruta).exists():
            pix = QPixmap(ruta).scaled(
                136, 136,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._img_preview.setPixmap(pix)
            self._img_preview.setStyleSheet(
                "border: 1px solid #223044; border-radius: 8px; "
                "background: #0a0f15;"
            )
        else:
            self._img_preview.clear()
            self._img_preview.setText("Sin imagen")
            self._img_preview.setStyleSheet(
                "color: #7b8a9d; border: 1px dashed #223044; "
                "border-radius: 8px; background: #0a0f15;"
            )

    def _elegir_imagen(self) -> None:
        ruta, _ = QFileDialog.getOpenFileName(
            self, "Imagen del producto", "",
            "Imágenes (*.png *.jpg *.jpeg *.webp)",
        )
        if not ruta:
            return
        self._imagen_temp = ruta
        self._lbl_img.setText(Path(ruta).name)
        self._actualizar_preview()

    def _validar(self) -> None:
        nombre = self.nombre.text().strip()
        if not nombre:
            self.nombre.setFocus()
            return

        if self._imagen_temp:
            Paths.ensure()
            ext = Path(self._imagen_temp).suffix or ".png"
            safe = "".join(
                c for c in nombre if c.isalnum() or c in " -_"
            )[:30].strip().replace(" ", "_") or "producto"
            destino = Paths.IMAGES / f"prod_{safe}_{int(time.time())}{ext}"
            try:
                shutil.copy2(self._imagen_temp, destino)
            except OSError as exc:
                QMessageBox.warning(self, "Imagen", f"No se pudo copiar: {exc}")
                return
            self._imagen = str(destino)

        self.accept()

    def datos(self) -> dict:
        return {
            "nombre": self.nombre.text().strip(),
            "descripcion": self.descripcion.toPlainText().strip(),
            "precio": self.precio.value(),
            "categoria": self.categoria.currentText().strip() or "General",
            "imagen_path": self._imagen,
            "disponible": self.disponible.isChecked(),
        }
