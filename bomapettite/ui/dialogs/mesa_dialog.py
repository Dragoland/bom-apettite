"""Alta y edición de mesas."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QSpinBox,
)

from bomapettite.core.models import Mesa


class MesaDialog(QDialog):
    def __init__(self, mesa: Mesa | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Nueva mesa" if mesa is None else f"Editar mesa {mesa.numero}")
        self.setMinimumWidth(320)
        self.mesa = mesa

        form = QFormLayout(self)
        self.numero = QSpinBox()
        self.numero.setRange(1, 999)
        self.numero.setValue(mesa.numero if mesa else 1)
        self.nombre = QLineEdit(mesa.nombre if mesa else "")
        self.nombre.setPlaceholderText("Ej: Terraza 1")
        self.activa = QCheckBox("Mesa activa")
        self.activa.setChecked(mesa.activa if mesa else True)

        form.addRow("Número", self.numero)
        form.addRow("Nombre", self.nombre)
        form.addRow("", self.activa)

        botones = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        botones.button(QDialogButtonBox.StandardButton.Ok).setObjectName("primary")
        botones.accepted.connect(self._validar)
        botones.rejected.connect(self.reject)
        form.addRow(botones)

    def _validar(self) -> None:
        if not self.nombre.text().strip():
            self.nombre.setFocus()
            return
        self.accept()

    def datos(self) -> dict:
        return {
            "numero": self.numero.value(),
            "nombre": self.nombre.text().strip(),
            "activa": self.activa.isChecked(),
        }