"""Configuración de impresora térmica con test de impresión."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QGroupBox,
    QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QSpinBox,
    QVBoxLayout, QWidget,
)

from bomapettite.core import escpos


class ImpresoraDialog(QDialog):
    """Editor de los campos de impresora de `Settings`.

    El diálogo NO guarda Settings; solo los expone en `datos()`. El caller
    (`ConfiguracionTab._configurar_impresora`) es quien los persiste.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Configurar impresora térmica")
        self.setMinimumWidth(440)
        self._build_ui()
        self._cargar_valores_iniciales()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.tipo = QComboBox()
        self.tipo.addItem("Sin impresora", "ninguna")
        self.tipo.addItem("Red (WiFi / Ethernet)", "network")
        self.tipo.addItem("USB", "usb")
        self.tipo.addItem("CUPS (cola del sistema)", "cups")
        self.tipo.currentIndexChanged.connect(self._on_tipo_cambiado)
        form.addRow("Tipo:", self.tipo)
        layout.addLayout(form)

        # Grupo: Red
        self.grupo_red = QGroupBox("Red")
        f_red = QFormLayout(self.grupo_red)
        self.ip = QLineEdit()
        self.ip.setPlaceholderText("Ej: 192.168.1.50")
        self.puerto = QSpinBox()
        self.puerto.setRange(1, 65535)
        self.puerto.setValue(9100)
        f_red.addRow("IP:", self.ip)
        f_red.addRow("Puerto:", self.puerto)
        layout.addWidget(self.grupo_red)

        # Grupo: USB
        self.grupo_usb = QGroupBox("USB")
        f_usb = QFormLayout(self.grupo_usb)
        row_usb = QHBoxLayout()
        self.vendor = QLineEdit()
        self.vendor.setPlaceholderText("Vendor ID (hex, ej: 04B8)")
        self.product = QLineEdit()
        self.product.setPlaceholderText("Product ID (hex, ej: 0E15)")
        row_usb.addWidget(QLabel("VID:"))
        row_usb.addWidget(self.vendor, 1)
        row_usb.addWidget(QLabel("PID:"))
        row_usb.addWidget(self.product, 1)
        btn_detectar = QPushButton("Detectar")
        btn_detectar.clicked.connect(self._detectar_usb)
        f_usb.addRow("IDs:", row_usb)
        f_usb.addRow("", btn_detectar)
        layout.addWidget(self.grupo_usb)

        # Grupo: CUPS
        self.grupo_cups = QGroupBox("CUPS")
        f_cups = QFormLayout(self.grupo_cups)
        self.cola_cups = QLineEdit()
        self.cola_cups.setPlaceholderText("Nombre de la cola (vacío = default)")
        f_cups.addRow("Cola:", self.cola_cups)
        layout.addWidget(self.grupo_cups)

        # Test
        row_test = QHBoxLayout()
        btn_test = QPushButton("Imprimir ticket de prueba")
        btn_test.clicked.connect(self._test)
        row_test.addWidget(btn_test)
        row_test.addStretch(1)
        layout.addLayout(row_test)

        # OK / Cancel
        botones = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        botones.button(QDialogButtonBox.StandardButton.Ok).setObjectName("primary")
        botones.accepted.connect(self.accept)
        botones.rejected.connect(self.reject)
        layout.addWidget(botones)

        self._on_tipo_cambiado(0)

    def _cargar_valores_iniciales(self) -> None:
        from bomapettite.config import Settings

        s = Settings.load()
        idx = self.tipo.findData(getattr(s, "impresora_tipo", "ninguna"))
        if idx >= 0:
            self.tipo.setCurrentIndex(idx)
        self.ip.setText(getattr(s, "impresora_ip", ""))
        self.puerto.setValue(getattr(s, "impresora_puerto", 9100))
        vid = getattr(s, "impresora_vendor", 0)
        pid = getattr(s, "impresora_product", 0)
        self.vendor.setText(f"{vid:04X}" if vid else "")
        self.product.setText(f"{pid:04X}" if pid else "")
        self.cola_cups.setText(getattr(s, "impresora_cups", ""))

    def _on_tipo_cambiado(self, _idx: int) -> None:
        tipo = self.tipo.currentData()
        self.grupo_red.setVisible(tipo == "network")
        self.grupo_usb.setVisible(tipo == "usb")
        self.grupo_cups.setVisible(tipo == "cups")

    def _detectar_usb(self) -> None:
        devices = escpos.autodetectar_usb()
        if not devices:
            QMessageBox.information(
                self, "USB",
                "No se detectaron impresoras USB conocidas.\n\n"
                "Verifica que:\n"
                "• La impresora esté encendida y conectada.\n"
                "• Hayas instalado 'pyusb': pip install pyusb\n"
                "• En Linux, el usuario esté en el grupo 'lp'.",
            )
            return
        d = devices[0]
        self.vendor.setText(f"{d['vendor_id']:04X}")
        self.product.setText(f"{d['product_id']:04X}")
        QMessageBox.information(
            self, "USB detectada",
            f"{d['descripcion']}\nVID:{d['vendor_id']:04X} PID:{d['product_id']:04X}",
        )

    def _test(self) -> None:
        cfg = self._build_config()
        if cfg.tipo == "ninguna":
            QMessageBox.information(self, "Test", "Selecciona un tipo de impresora primero.")
            return
        contenido = (
            "*** PRUEBA DE IMPRESORA ***\n"
            "==========================\n"
            "BomApettite v3.0\n"
            "Si lees esto, la impresora funciona.\n"
            "==========================\n\n\n\n"
        )
        ok, msg = escpos.imprimir(cfg, contenido)
        if ok:
            QMessageBox.information(self, "Test", f"✓ {msg}")
        else:
            QMessageBox.warning(self, "Test fallido", msg)

    def _build_config(self) -> escpos.PrinterConfig:
        tipo = self.tipo.currentData()
        try:
            vid = int(self.vendor.text().strip() or "0", 16)
        except ValueError:
            vid = 0
        try:
            pid = int(self.product.text().strip() or "0", 16)
        except ValueError:
            pid = 0
        return escpos.PrinterConfig(
            tipo=tipo,
            ip=self.ip.text().strip(),
            puerto=self.puerto.value(),
            vendor_id=vid,
            product_id=pid,
            nombre_cups=self.cola_cups.text().strip(),
        )

    def datos(self) -> dict:
        cfg = self._build_config()
        return {
            "impresora_tipo": cfg.tipo,
            "impresora_ip": cfg.ip,
            "impresora_puerto": cfg.puerto,
            "impresora_vendor": cfg.vendor_id,
            "impresora_product": cfg.product_id,
            "impresora_cups": cfg.nombre_cups,
        }
