"""Diálogo de cobro en efectivo con teclado numérico y cálculo de cambio."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QVBoxLayout,
)

from bomapettite.core.tickets import guardar_ticket, ticket_pago


class PagoDialog(QDialog):
    def __init__(
        self,
        pedido_id: int,
        total: float,
        moneda: str,
        mesa: str,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Cobrar pedido #{pedido_id}")
        self.setMinimumWidth(380)
        self.pedido_id = pedido_id
        self.total = total
        self.moneda = moneda
        self.mesa = mesa
        self._pagado = False

        layout = QVBoxLayout(self)
        info = QLabel(f"Total a cobrar: <b>{moneda}{total:.2f}</b>")
        info.setObjectName("title")
        layout.addWidget(info)

        self._recibido = QLineEdit()
        self._recibido.setPlaceholderText("Efectivo recibido")
        self._recibido.textChanged.connect(self._calcular)
        layout.addWidget(self._recibido)

        self._cambio = QLabel("Cambio: —")
        self._cambio.setObjectName("title")
        layout.addWidget(self._cambio)

        teclado = QGridLayout()
        teclas = ["1", "2", "3", "4", "5", "6", "7", "8", "9", ".", "0", "⌫"]
        for i, t in enumerate(teclas):
            btn = QPushButton(t)
            btn.setMinimumHeight(44)
            btn.clicked.connect(lambda _c=False, k=t: self._tecla(k))
            teclado.addWidget(btn, i // 3, i % 3)
        layout.addLayout(teclado)

        rapidos = QHBoxLayout()
        for monto in (self.total, 100, 200, 500, 1000):
            b = QPushButton(f"{moneda}{monto:g}")
            b.clicked.connect(lambda _c=False, m=monto: self._fijar(m))
            rapidos.addWidget(b)
        layout.addLayout(rapidos)

        botones = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        botones.button(QDialogButtonBox.StandardButton.Ok).setText("Confirmar pago")
        botones.button(QDialogButtonBox.StandardButton.Ok).setObjectName("primary")
        botones.accepted.connect(self._aceptar)
        botones.rejected.connect(self.reject)
        layout.addWidget(botones)

    def _tecla(self, k: str) -> None:
        if k == "⌫":
            self._recibido.setText(self._recibido.text()[:-1])
        else:
            self._recibido.setText(self._recibido.text() + k)

    def _fijar(self, monto: float) -> None:
        self._recibido.setText(f"{monto:g}")

    def _valor(self) -> float:
        try:
            return float(self._recibido.text())
        except ValueError:
            return 0.0

    def _calcular(self) -> None:
        cambio = self._valor() - self.total
        self._cambio.setText(
            f"Cambio: {self.moneda}{cambio:.2f}" if cambio >= 0 else "Falta dinero"
        )

    def _aceptar(self) -> None:
        if self._valor() < self.total:
            self._cambio.setText("⚠ El efectivo recibido es insuficiente")
            return

        # FIX (A9): antes el nombre del ticket era `pago_{monto}.txt` — dos
        # cobros del mismo monto sobrescribían el archivo. Ahora incluimos
        # el id del pedido y un timestamp.
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        nombre = f"pago_{self.pedido_id}_{ts}"
        guardar_ticket(nombre, ticket_pago(
            pedido_id=self.pedido_id,
            mesa=self.mesa,
            monto=self.total,
            recibido=self._valor(),
            cambio=self._valor() - self.total,
            moneda=self.moneda,
        ))
        self._pagado = True
        self.accept()

    def exec(self) -> bool:  # type: ignore[override]
        super().exec()
        return self._pagado