"""Configuración del local. Todo envuelto en QScrollArea."""

from __future__ import annotations

import shutil
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QFormLayout,
    QFrame, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
    QPushButton, QScrollArea, QSpinBox, QVBoxLayout, QWidget,
)

from bomapettite.config import COLORES, MONEDAS, Paths, Settings
from bomapettite.core.sounds import play_new_order
from bomapettite.ui import icons


class ConfiguracionTab(QWidget):
    settings_saved = Signal()

    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self._s = settings
        self._logo_path = settings.logo_path
        self._build_ui()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        header = QLabel("Configuración del local")
        header.setObjectName("section-title")
        layout.addWidget(header)

        # ============ IDENTIDAD ============
        g1 = QGroupBox("Identidad")
        f1 = QFormLayout(g1)
        self.nombre = QLineEdit(self._s.nombre_local)
        self.eslogan = QLineEdit(self._s.eslogan)
        self.direccion = QLineEdit(self._s.direccion)
        self.telefono_fijo = QLineEdit(self._s.telefono_fijo)
        self.telefono_fijo.setPlaceholderText("Ej: 53 7 123 4567")
        self.telefono_movil = QLineEdit(self._s.telefono_movil)
        self.telefono_movil.setPlaceholderText("Ej: +53 5 123 4567")
        self.email = QLineEdit(self._s.email)
        self.bienvenida = QLineEdit(self._s.mensaje_bienvenida)

        self.logo_preview = QLabel()
        self.logo_preview.setFixedSize(120, 120)
        self.logo_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        btn_logo = QPushButton("  Elegir…")
        btn_logo.setIcon(icons.icon("image", "#37a9e4"))
        btn_logo.clicked.connect(self._elegir_logo)
        col_logo = QVBoxLayout()
        col_logo.addWidget(btn_logo)
        col_logo.addStretch(1)
        fila_logo = QHBoxLayout()
        fila_logo.addWidget(self.logo_preview)
        fila_logo.addLayout(col_logo, 1)

        for lbl, widget in (
            ("Nombre", self.nombre),
            ("Eslogan", self.eslogan),
            ("Dirección", self.direccion),
            ("Teléfono fijo", self.telefono_fijo),
            ("Teléfono móvil", self.telefono_movil),
            ("Email", self.email),
            ("Mensaje de bienvenida", self.bienvenida),
        ):
            f1.addRow(lbl, widget)
        f1.addRow("Logo", fila_logo)
        layout.addWidget(g1)
        self._actualizar_logo_preview()

        # ============ REDES SOCIALES ============
        g_social = QGroupBox("Redes sociales")
        f_social = QFormLayout(g_social)
        self.facebook = QLineEdit(self._s.facebook)
        self.facebook.setPlaceholderText("https://facebook.com/tu_pagina o @usuario")
        self.instagram = QLineEdit(self._s.instagram)
        self.instagram.setPlaceholderText("https://instagram.com/tu_usuario o @usuario")
        self.youtube = QLineEdit(self._s.youtube)
        self.youtube.setPlaceholderText("https://youtube.com/@tu_canal o @canal")
        self.twitter = QLineEdit(self._s.twitter)
        self.twitter.setPlaceholderText("https://x.com/tu_usuario o @usuario")
        for lbl, widget in (
            ("Facebook", self.facebook),
            ("Instagram", self.instagram),
            ("YouTube", self.youtube),
            ("Twitter/X", self.twitter),
        ):
            f_social.addRow(lbl, widget)
        layout.addWidget(g_social)

        # ============ OPERACIÓN ============
        g2 = QGroupBox("Operación")
        f2 = QFormLayout(g2)
        self.moneda = QComboBox()
        self.moneda.addItems(MONEDAS)
        self.moneda.setCurrentText(self._s.moneda)
        self.impuesto = QDoubleSpinBox()
        self.impuesto.setRange(0, 100)
        self.impuesto.setValue(self._s.impuesto)
        self.propina = QLineEdit(self._s.propina_sugerida)
        self.tiempo = QSpinBox()
        self.tiempo.setRange(1, 180)
        self.tiempo.setValue(self._s.tiempo_estimado)
        self.tiempo.setSuffix(" min")
        self.color = QComboBox()
        self.color.addItems(list(COLORES.keys()))
        clave = next(
            (k for k, v in COLORES.items() if v == self._s.color_primario),
            "Arch Azul",
        )
        self.color.setCurrentText(clave)
        self.puerto = QSpinBox()
        self.puerto.setRange(1024, 65535)
        self.puerto.setValue(self._s.puerto)
        for lbl, widget in (
            ("Moneda", self.moneda),
            ("Impuesto %", self.impuesto),
            ("Propina sugerida", self.propina),
            ("Tiempo estimado", self.tiempo),
            ("Color del local", self.color),
            ("Puerto del servidor", self.puerto),
        ):
            f2.addRow(lbl, widget)
        layout.addWidget(g2)

        # ============ APARIENCIA ============
        g_ui = QGroupBox("Apariencia")
        f_ui = QFormLayout(g_ui)
        self.font_size = QSpinBox()
        self.font_size.setRange(10, 20)
        self.font_size.setValue(self._s.font_size)
        self.font_size.setSuffix(" px")
        self.font_size.setToolTip(
            "Tamaño base de la letra en toda la app. 13 px es el recomendado."
        )
        f_ui.addRow("Tamaño de fuente", self.font_size)
        layout.addWidget(g_ui)

        # ============ IMPRESORA ============
        g_impresora = QGroupBox("Impresora térmica")
        f_impresora = QFormLayout(g_impresora)
        self._impresora_resumen = QLabel(self._texto_resumen_impresora())
        self._impresora_resumen.setObjectName("muted")
        btn_config_impresora = QPushButton("  Configurar…")
        btn_config_impresora.setIcon(icons.icon("printer", "#37a9e4"))
        btn_config_impresora.clicked.connect(self._configurar_impresora)
        fila_impresora = QHBoxLayout()
        fila_impresora.addWidget(self._impresora_resumen, 1)
        fila_impresora.addWidget(btn_config_impresora)
        f_impresora.addRow("Estado:", fila_impresora)

        self._chk_auto_cocina = QCheckBox(
            "Imprimir automáticamente al llegar un pedido (cocina)"
        )
        self._chk_auto_cocina.setChecked(self._s.auto_imprimir_cocina)
        self._chk_auto_cliente = QCheckBox(
            "Imprimir al marcar como entregado (cliente)"
        )
        self._chk_auto_cliente.setChecked(self._s.auto_imprimir_cliente)
        f_impresora.addRow("", self._chk_auto_cocina)
        f_impresora.addRow("", self._chk_auto_cliente)
        layout.addWidget(g_impresora)

        # ============ BOTONES ============
        fila = QHBoxLayout()
        btn_guardar = QPushButton("  Guardar configuración")
        btn_guardar.setObjectName("primary")
        btn_guardar.setIcon(icons.icon("save", "#06121b"))
        btn_guardar.clicked.connect(self._guardar)
        btn_sonido = QPushButton("  Probar sonido")
        btn_sonido.setIcon(icons.icon("check", "#7fae87"))
        btn_sonido.clicked.connect(play_new_order)
        fila.addWidget(btn_guardar)
        fila.addWidget(btn_sonido)
        fila.addStretch(1)
        layout.addLayout(fila)
        layout.addStretch(1)

        scroll.setWidget(container)
        outer.addWidget(scroll)

    def actualizar_settings(self, settings: Settings) -> None:
        self._s = settings
        self._logo_path = settings.logo_path
        self._actualizar_logo_preview()
        self._impresora_resumen.setText(self._texto_resumen_impresora())

    def _texto_resumen_impresora(self) -> str:
        s = self._s
        tipo = s.impresora_tipo
        if tipo == "ninguna":
            return "Sin impresora configurada"
        if tipo == "network":
            return f"Red {s.impresora_ip}:{s.impresora_puerto}"
        if tipo == "usb":
            return f"USB {s.impresora_vendor:04X}:{s.impresora_product:04X}"
        if tipo == "cups":
            return f"CUPS: {s.impresora_cups or '(predeterminada)'}"
        return "—"

    def _configurar_impresora(self) -> None:
        from bomapettite.ui.dialogs.impresora_dialog import ImpresoraDialog

        dlg = ImpresoraDialog(self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        for k, v in dlg.datos().items():
            setattr(self._s, k, v)
        try:
            self._s.save()
        except OSError as exc:
            QMessageBox.warning(self, "Impresora", f"No se pudo guardar: {exc}")
            return
        self._impresora_resumen.setText(self._texto_resumen_impresora())
        self.settings_saved.emit()

    def _actualizar_logo_preview(self) -> None:
        if self._logo_path and Path(self._logo_path).exists():
            pix = QPixmap(self._logo_path).scaled(
                116, 116,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.logo_preview.setPixmap(pix)
            self.logo_preview.setStyleSheet(
                "border: 1px solid #223044; border-radius: 8px; background: #0a0f15;"
            )
        else:
            self.logo_preview.clear()
            self.logo_preview.setText("Sin logo")
            self.logo_preview.setStyleSheet(
                "color: #7b8a9d; border: 1px dashed #223044; "
                "border-radius: 8px; background: #0a0f15;"
            )

    def _elegir_logo(self) -> None:
        ruta, _ = QFileDialog.getOpenFileName(
            self, "Logo", "", "Imágenes (*.png *.jpg *.jpeg *.webp)"
        )
        if not ruta:
            return

        Paths.ensure()
        origen = Path(ruta)
        sufijo = origen.suffix.lower()
        if sufijo == ".jpeg":
            sufijo = ".jpg"
        destino = Paths.ASSETS / f"logo{sufijo}"

        for viejo in Paths.ASSETS.glob("logo.*"):
            if viejo != destino:
                viejo.unlink(missing_ok=True)

        try:
            shutil.copy2(origen, destino)
        except OSError as exc:
            QMessageBox.warning(self, "Logo", f"No se pudo copiar: {exc}")
            return

        self._logo_path = str(destino)
        self._actualizar_logo_preview()

    def _guardar(self) -> None:
        s = self._s
        s.nombre_local = self.nombre.text().strip() or "BomApettite"
        s.eslogan = self.eslogan.text().strip()
        s.direccion = self.direccion.text().strip()
        s.telefono_fijo = self.telefono_fijo.text().strip()
        s.telefono_movil = self.telefono_movil.text().strip()
        s.email = self.email.text().strip()
        s.mensaje_bienvenida = self.bienvenida.text().strip()
        s.facebook = self.facebook.text().strip()
        s.instagram = self.instagram.text().strip()
        s.youtube = self.youtube.text().strip()
        s.twitter = self.twitter.text().strip()
        s.logo_path = self._logo_path
        s.moneda = self.moneda.currentText()
        s.impuesto = self.impuesto.value()
        s.propina_sugerida = self.propina.text().strip()
        s.tiempo_estimado = self.tiempo.value()
        s.color_primario = COLORES[self.color.currentText()]
        s.puerto = self.puerto.value()
        s.font_size = self.font_size.value()
        s.auto_imprimir_cocina = self._chk_auto_cocina.isChecked()
        s.auto_imprimir_cliente = self._chk_auto_cliente.isChecked()
        try:
            s.save()
        except OSError as exc:
            QMessageBox.warning(self, "Configuración", f"No se pudo guardar: {exc}")
            return
        self.settings_saved.emit()
