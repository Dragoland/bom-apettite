"""Vista previa del QR de una mesa con URL y acciones."""

from __future__ import annotations

import logging
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication, QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
)

from bomapettite.core.qr import generar_qr_mesa, url_carta

log = logging.getLogger(__name__)


class QrViewerDialog(QDialog):
    def __init__(
        self,
        numero: int,
        mesa_id: int,
        ip: str,
        puerto: int,
        nombre: str | None = None,
        parent=None,
        url_override: str | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"QR — {nombre or f'Mesa {numero}'}")
        self.setMinimumWidth(340)

        url = url_override or url_carta(ip, puerto, mesa_id)
        try:
            ruta = generar_qr_mesa(numero, url, nombre=nombre)
            self._ruta = ruta
        except Exception as exc:
            log.error("No se pudo generar QR: %s", exc)
            self._ruta = None

        layout = QVBoxLayout(self)
        img = QLabel()
        img.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if self._ruta and self._ruta.exists():
            img.setPixmap(
                QPixmap(str(self._ruta)).scaledToWidth(
                    280, Qt.TransformationMode.SmoothTransformation
                )
            )
        else:
            img.setText("⚠ No se pudo generar el QR")
        layout.addWidget(img)

        lbl_url = QLabel(url)
        lbl_url.setObjectName("muted")
        lbl_url.setWordWrap(True)
        layout.addWidget(lbl_url)

        fila = QHBoxLayout()
        btn_copiar = QPushButton("Copiar URL")
        btn_copiar.clicked.connect(
            lambda: QApplication.clipboard().setText(url)
        )
        btn_abrir = QPushButton("Abrir PNG")
        btn_abrir.clicked.connect(self._abrir_png)
        btn_abrir.setEnabled(self._ruta is not None and self._ruta.exists())
        btn_cerrar = QPushButton("Cerrar")
        btn_cerrar.setObjectName("primary")
        btn_cerrar.clicked.connect(self.accept)
        fila.addWidget(btn_copiar)
        fila.addWidget(btn_abrir)
        fila.addStretch(1)
        fila.addWidget(btn_cerrar)
        layout.addLayout(fila)

    def _abrir_png(self) -> None:
        if not self._ruta or not self._ruta.exists():
            return
        ruta = str(self._ruta)
        if sys.platform == "win32":
            subprocess.Popen(["explorer", "/select,", ruta])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-R", ruta])
        else:
            subprocess.Popen(["xdg-open", str(Path(ruta).parent)])
