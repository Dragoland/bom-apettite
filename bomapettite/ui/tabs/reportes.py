"""Reportes y exportación (Excel / CSV / JSON)."""

from __future__ import annotations

import subprocess
import sys

from PySide6.QtCore import QDate, Signal
from PySide6.QtWidgets import (
    QComboBox, QDateEdit, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout,
    QLabel, QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from bomapettite.config import Paths, Settings
from bomapettite.core import reports


class ReportesTab(QWidget):
    mensaje = Signal(str)

    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self.settings = settings
        self._build_ui()
        self._actualizar()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        titulo = QLabel("Reportes y estadísticas")
        titulo.setObjectName("title")
        layout.addWidget(titulo)

        grupo_periodo = QGroupBox("Período")
        form = QFormLayout(grupo_periodo)
        self._preset = QComboBox()
        self._preset.addItems(["Hoy", "Últimos 7 días", "Últimos 30 días", "Personalizado"])
        self._preset.currentIndexChanged.connect(self._cambio_preset)
        self._desde = QDateEdit(QDate.currentDate().addDays(-6))
        self._hasta = QDateEdit(QDate.currentDate())
        for d in (self._desde, self._hasta):
            d.setCalendarPopup(True)
            d.setDisplayFormat("dd/MM/yyyy")
            d.dateChanged.connect(lambda *_a: self._actualizar())
        form.addRow("Rango", self._preset)
        form.addRow("Desde", self._desde)
        form.addRow("Hasta", self._hasta)
        layout.addWidget(grupo_periodo)

        grupo_resumen = QGroupBox("Resumen")
        grid = QGridLayout(grupo_resumen)
        self._labels: dict[str, QLabel] = {}
        for i, clave in enumerate(("pedidos", "ingresos", "ticket_promedio")):
            k = QLabel(clave.replace("_", " ").capitalize() + ":")
            k.setObjectName("muted")
            v = QLabel("—")
            v.setObjectName("title")
            grid.addWidget(k, i, 0)
            grid.addWidget(v, i, 1)
            self._labels[clave] = v
        layout.addWidget(grupo_resumen)

        botones = QHBoxLayout()
        for texto, fn, primario in (
            ("Exportar Excel", reports.exportar_excel, True),
            ("Exportar CSV", reports.exportar_csv, False),
            ("Exportar JSON", reports.exportar_json, False),
        ):
            b = QPushButton(texto)
            if primario:
                b.setObjectName("primary")
            b.clicked.connect(lambda _c=False, f=fn: self._exportar(f))
            botones.addWidget(b)
        botones.addStretch(1)
        layout.addLayout(botones)
        layout.addStretch(1)

    def actualizar_settings(self, settings: Settings) -> None:
        self.settings = settings
        self._actualizar()

    def _cambio_preset(self, idx: int) -> None:
        hoy = QDate.currentDate()
        if idx == 0:
            self._desde.setDate(hoy)
            self._hasta.setDate(hoy)
        elif idx == 1:
            self._desde.setDate(hoy.addDays(-6))
            self._hasta.setDate(hoy)
        elif idx == 2:
            self._desde.setDate(hoy.addDays(-29))
            self._hasta.setDate(hoy)
        self._desde.setEnabled(idx == 3)
        self._hasta.setEnabled(idx == 3)
        self._actualizar()

    def periodo(self):
        return self._desde.date().toPython(), self._hasta.date().toPython()

    def _actualizar(self) -> None:
        try:
            data = reports.resumen(self.periodo())
            self._labels["pedidos"].setText(str(data["pedidos"]))
            self._labels["ingresos"].setText(
                f"{self.settings.moneda}{data['ingresos']:.2f}"
            )
            self._labels["ticket_promedio"].setText(
                f"{self.settings.moneda}{data['ticket_promedio']:.2f}"
            )
        except Exception:
            for lbl in self._labels.values():
                lbl.setText("—")

    def _exportar(self, funcion) -> None:
        try:
            ruta = funcion(self.periodo())
        except Exception as exc:
            # FIX (M4): antes solo se capturaba RuntimeError; cualquier
            # PermissionError (archivo abierto en Excel), OSError o TypeError
            # dejaba la app crasheando.
            QMessageBox.warning(self, "Exportar", str(exc))
            return

        self.mensaje.emit(f"Reporte exportado: {ruta.name}")
        resp = QMessageBox.question(
            self, "Exportar", "¿Abrir la carpeta de exportación?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resp == QMessageBox.StandardButton.Yes:
            self._abrir_carpeta(Paths.EXPORTS)

    @staticmethod
    def _abrir_carpeta(carpeta) -> None:
        if sys.platform == "win32":
            subprocess.Popen(["explorer", str(carpeta)])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(carpeta)])
        else:
            subprocess.Popen(["xdg-open", str(carpeta)])

    def exportar_hoy(self) -> None:
        self._preset.setCurrentIndex(0)
        self._exportar(reports.exportar_excel)