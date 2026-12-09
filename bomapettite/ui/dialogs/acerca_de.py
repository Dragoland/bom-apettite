"""Diálogo «Acerca de»: programa, componentes, autor y contacto."""

from __future__ import annotations

import logging
import platform
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl, qVersion
from PySide6.QtGui import QDesktopServices, QGuiApplication, QPixmap
from PySide6.QtWidgets import (
    QDialog, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout, QLabel,
    QPushButton, QTabWidget, QVBoxLayout, QWidget,
)

from bomapettite import __version__
from bomapettite.config import Paths, Settings
from bomapettite.ui import icons

log = logging.getLogger(__name__)

_AUTHOR = "Dragoland"
_GITHUB = "https://github.com/Dragoland"
_REPO = "https://github.com/Dragoland/bom-apettite"
_TELEGRAM = "https://t.me/Dragoland_OP"
_WEB = "https://bitcriollo.pages.dev"
_LICENSE = "MIT"
_COPYRIGHT = "© 2026 Dragoland — UCI La Habana"
_TAGLINE = "Sistema de pedidos por QR para restaurantes · 100% offline"

_DESCRIPCION = (
    "<b>BomApettite</b> es un sistema de gestión de pedidos para restaurantes "
    "y cafeterías que permite a los clientes ordenar directamente desde su "
    "móvil escaneando el código QR de su mesa. El panel de escritorio centraliza "
    "cocina, caja y reportes. Funciona <b>100% offline</b> en la red WiFi del "
    "local, sin internet ni nube."
)

_BIO = (
    f"<b>{_AUTHOR}</b> es el creador de BomApettite y desarrolla bajo la marca "
    "<b>BitCriollo</b>, un proyecto que ofrece servicios informáticos en Cuba y "
    "desarrollo de software a medida. Estudiante de la Universidad de Ciencias "
    "Informáticas (UCI) de La Habana y autodidacta por naturaleza. Su visión es "
    "crear software útil, tanto local como global, aportando su grano de arena "
    "al mundo del Open Source."
)

_FUNCIONALIDADES: list[tuple[str, str]] = [
    ("qr",        "Mesas con QR único"),
    ("menu",      "Carta digital buscable"),
    ("orders",    "Monitor de pedidos"),
    ("dashboard", "Dashboard con gráficos"),
    ("reports",   "Reportes Excel/CSV/JSON"),
    ("printer",   "Impresión térmica ESC/POS"),
    ("money",     "Cobro con cálculo de cambio"),
    ("settings",  "Configuración del local"),
]

_STACK: list[tuple[str, list[str], str]] = [
    ("Backend",   ["Python 3.10+", "FastAPI", "SQLAlchemy 2.0", "SQLite"], "#3776ab"),
    ("Desktop",   ["PySide6", "Qt 6", "QtAwesome", "QtCharts"],            "#41cd52"),
    ("Web",       ["HTML5", "CSS3", "JavaScript"],                          "#f7df1e"),
    ("Reportes",  ["openpyxl"],                                             "#00d4aa"),
    ("Impresión", ["python-escpos", "CUPS"],                                "#e5534b"),
]


class AcercaDeDialog(QDialog):
    """Información del programa, del stack y del autor."""

    def __init__(
        self, settings: Settings, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self._settings = settings
        self._component_labels: dict[str, QLabel] = {}

        self.setWindowTitle("Acerca de BomApettite")
        self.setWindowIcon(icons.app_icon())
        self.setMinimumSize(760, 620)
        self.setModal(True)

        self._build_ui()
        self._cargar_componentes()

    def info_text(self) -> str:
        from bomapettite.core.db import get_db_session
        from bomapettite.core.models import Mesa, Pedido, Producto

        db_stats = "no disponible"
        try:
            with get_db_session() as s:
                db_stats = (
                    f"{s.query(Mesa).count()} mesas · "
                    f"{s.query(Producto).count()} productos · "
                    f"{s.query(Pedido).count()} pedidos"
                )
        except Exception as exc:
            log.debug("No se pudo leer stats: %s", exc)

        db_size = "no disponible"
        try:
            if Paths.DB.exists():
                size = Paths.DB.stat().st_size
                db_size = (
                    f"{size / 1024:.1f} KB" if size < 1024 * 1024
                    else f"{size / (1024 * 1024):.2f} MB"
                )
        except OSError:
            pass

        printer = "sin impresora"
        tipo = self._settings.impresora_tipo
        if tipo == "network":
            printer = f"red {self._settings.impresora_ip}:{self._settings.impresora_puerto}"
        elif tipo == "usb":
            printer = (
                f"USB {self._settings.impresora_vendor:04X}:"
                f"{self._settings.impresora_product:04X}"
            )
        elif tipo == "cups":
            printer = f"CUPS {self._settings.impresora_cups or '(predeterminada)'}"

        lines = [
            f"BomApettite {__version__} · {_COPYRIGHT}",
            f"Código: {_REPO}",
            "",
            "─── Componentes ───",
        ]
        for k, lbl in self._component_labels.items():
            lines.append(f"{k}: {lbl.text()}")
        lines += [
            "",
            "─── Estado ───",
            f"Datos: {Paths.BASE}",
            f"DB: {db_size} · {db_stats}",
            f"Impresora: {printer}",
        ]
        return "\n".join(lines)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.addLayout(self._build_header())

        tabs = QTabWidget()
        tabs.addTab(self._build_programa_tab(), "Programa")
        tabs.addTab(self._build_autor_tab(), "Sobre el autor")
        layout.addWidget(tabs, 1)
        layout.addWidget(self._build_footer())

    def _build_header(self) -> QHBoxLayout:
        header = QHBoxLayout()
        header.setSpacing(18)

        logo = QLabel()
        logo.setFixedSize(88, 88)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # Usa el mismo helper que la ventana principal
        logo.setPixmap(icons.app_logo_pixmap(80))
        logo.setStyleSheet(
            "background: #0a0f15; border: 1px solid #223044; border-radius: 12px;"
        )
        header.addWidget(logo)

        texts = QVBoxLayout()
        texts.setSpacing(4)
        name = QLabel("BomApettite")
        name.setStyleSheet(
            "color: #1793d1; font-size: 26px; font-weight: 800; "
            "letter-spacing: -.01em;"
        )
        texts.addWidget(name)

        version_row = QHBoxLayout()
        version_row.setSpacing(8)
        ver = QLabel(f"Versión {__version__}")
        ver.setObjectName("muted")
        version_row.addWidget(ver)
        badge = QLabel("● ESTABLE")
        badge.setStyleSheet(
            "color: #7fae87; font-size: 10px; font-weight: 700; "
            "background: rgba(127, 174, 135, 0.12); padding: 3px 8px; "
            "border-radius: 8px;"
        )
        version_row.addWidget(badge)
        version_row.addStretch(1)
        texts.addLayout(version_row)

        tagline = QLabel(_TAGLINE)
        tagline.setObjectName("muted")
        tagline.setWordWrap(True)
        texts.addWidget(tagline)
        texts.addStretch(1)
        header.addLayout(texts, 1)
        return header

    def _build_programa_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(14)
        layout.setContentsMargins(10, 14, 10, 14)

        desc = QLabel(_DESCRIPCION)
        desc.setTextFormat(Qt.TextFormat.RichText)
        desc.setWordWrap(True)
        layout.addWidget(desc)

        gb_feats = QGroupBox("Funcionalidades")
        grid = QGridLayout(gb_feats)
        grid.setHorizontalSpacing(20)
        grid.setVerticalSpacing(10)
        for i, (icon_name, title) in enumerate(_FUNCIONALIDADES):
            row, col = divmod(i, 2)
            grid.addWidget(self._feature_item(icon_name, title), row, col)
        layout.addWidget(gb_feats)

        gb_stack = QGroupBox("Stack tecnológico")
        stack_layout = QVBoxLayout(gb_stack)
        stack_layout.setSpacing(8)
        for cat, techs, color in _STACK:
            row = QHBoxLayout()
            row.setSpacing(8)
            lbl = QLabel(f"<b>{cat}:</b>")
            lbl.setStyleSheet(
                "color: #7b8a9d; font-size: 12px; min-width: 80px;"
            )
            row.addWidget(lbl)
            for tech in techs:
                row.addWidget(self._tech_tag(tech, color))
            row.addStretch(1)
            stack_layout.addLayout(row)
        layout.addWidget(gb_stack)

        gb_comps = QGroupBox("Componentes instalados")
        form = QFormLayout(gb_comps)
        for key in ("Sistema", "Python", "Qt", "SQLAlchemy", "FastAPI"):
            lbl = QLabel("…")
            lbl.setObjectName("muted")
            lbl.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )
            self._component_labels[key] = lbl
            form.addRow(key, lbl)
        layout.addWidget(gb_comps)

        gb_lic = QGroupBox("Licencia")
        lic_layout = QVBoxLayout(gb_lic)
        lic = QLabel(
            f"<b>MIT</b>. El código fuente es libre, gratuito y modificable, "
            f"incluso para uso comercial. La <b>versión preparada</b> "
            f"(instalador firmado, soporte técnico y actualizaciones durante "
            f"un año) se adquiere por <b>100 USD</b> en "
            f'<a href="{_WEB}">{_WEB}</a>.'
        )
        lic.setTextFormat(Qt.TextFormat.RichText)
        lic.setOpenExternalLinks(True)
        lic.setWordWrap(True)
        lic_layout.addWidget(lic)

        legal = QLabel(
            "El software se distribuye «tal cual», sin garantías. Funciona "
            "100% offline en la red local y no requiere autenticación."
        )
        legal.setObjectName("muted")
        legal.setWordWrap(True)
        lic_layout.addWidget(legal)
        layout.addWidget(gb_lic)

        layout.addStretch(1)
        return page

    def _build_autor_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(16)
        layout.setContentsMargins(10, 14, 10, 14)

        header = QHBoxLayout()
        header.setSpacing(18)
        avatar = QLabel()
        avatar.setFixedSize(72, 72)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setPixmap(icons.pixmap("user", "#1793d1", 40))
        avatar.setStyleSheet(
            "background: #0a0f15; border: 1px solid #223044; border-radius: 50%;"
        )
        header.addWidget(avatar)

        info = QVBoxLayout()
        info.setSpacing(2)
        name = QLabel(_AUTHOR)
        name.setStyleSheet("color: #ece7df; font-size: 20px; font-weight: 700;")
        info.addWidget(name)
        rol = QLabel("Ingeniería en Ciencias Informáticas · UCI La Habana")
        rol.setStyleSheet(
            "color: #37a9e4; font-size: 12px; font-weight: 600;"
        )
        info.addWidget(rol)
        marca = QLabel("BitCriollo — Soluciones Digitales con Sabor")
        marca.setObjectName("muted")
        info.addWidget(marca)
        info.addStretch(1)
        header.addLayout(info, 1)
        layout.addLayout(header)

        bio = QLabel(_BIO)
        bio.setTextFormat(Qt.TextFormat.RichText)
        bio.setWordWrap(True)
        layout.addWidget(bio)

        gb_links = QGroupBox("Conecta conmigo")
        links = QHBoxLayout(gb_links)
        links.setSpacing(10)
        for text, url, icon_name, color in (
            ("GitHub",      _GITHUB,   "github",   "#24292e"),
            ("Repositorio", _REPO,     "code",     "#1793d1"),
            ("Telegram",    _TELEGRAM, "telegram", "#0088cc"),
            ("Sitio web",   _WEB,      "globe",    "#37a9e4"),
        ):
            links.addWidget(self._social_button(text, url, icon_name, color))
        links.addStretch(1)
        layout.addWidget(gb_links)

        thanks = QLabel(
            "¿Encontraste un bug o tienes una idea? Escríbeme por Telegram o "
            "abre un issue en GitHub. El botón «Copiar información» del pie "
            "adjunta todo lo necesario para diagnosticar tu caso."
        )
        thanks.setObjectName("muted")
        thanks.setWordWrap(True)
        layout.addWidget(thanks)
        layout.addStretch(1)
        return page

    def _build_footer(self) -> QWidget:
        footer = QWidget()
        layout = QVBoxLayout(footer)
        layout.setSpacing(10)
        layout.setContentsMargins(0, 4, 0, 0)

        copy = QLabel(
            f'{_COPYRIGHT} · Licencia {_LICENSE} · '
            f'<a href="{_REPO}">{_REPO}</a>'
        )
        copy.setTextFormat(Qt.TextFormat.RichText)
        copy.setOpenExternalLinks(True)
        copy.setObjectName("muted")
        copy.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(copy)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)

        btn_copy = QPushButton("  Copiar información")
        btn_copy.setIcon(icons.icon("notes", "#b4c2d3"))
        btn_copy.clicked.connect(self._copiar_info)
        buttons.addWidget(btn_copy)

        btn_docs = QPushButton("  Documentación")
        btn_docs.setIcon(icons.icon("menu", "#b4c2d3"))
        btn_docs.clicked.connect(self._abrir_docs)
        buttons.addWidget(btn_docs)

        btn_data = QPushButton("  Carpeta de datos")
        btn_data.setIcon(icons.icon("box", "#b4c2d3"))
        btn_data.clicked.connect(self._abrir_datos)
        buttons.addWidget(btn_data)

        buttons.addStretch(1)

        btn_close = QPushButton("Cerrar")
        btn_close.setObjectName("primary")
        btn_close.setMinimumHeight(34)
        btn_close.setDefault(True)
        btn_close.clicked.connect(self.accept)
        buttons.addWidget(btn_close)
        layout.addLayout(buttons)
        return footer

    def _feature_item(self, icon_name: str, title: str) -> QWidget:
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(8)
        ic = QLabel()
        ic.setPixmap(icons.pixmap(icon_name, "#1793d1", 18))
        ic.setFixedSize(18, 18)
        h.addWidget(ic)
        lbl = QLabel(title)
        lbl.setStyleSheet("color: #d9e2ec; font-size: 13px;")
        h.addWidget(lbl, 1)
        return w

    def _tech_tag(self, text: str, color: str) -> QLabel:
        tag = QLabel(text)
        tag.setStyleSheet(f"""
            QLabel {{
                background-color: {color}22;
                color: {color};
                padding: 4px 10px;
                border-radius: 6px;
                font-size: 11px;
                font-weight: 600;
                border: 1px solid {color}44;
            }}
        """)
        return tag

    def _social_button(
        self, text: str, url: str, icon_name: str, color: str
    ) -> QPushButton:
        btn = QPushButton(f"  {text}")
        btn.setIcon(icons.icon(icon_name, "#ffffff"))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setMinimumHeight(40)
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {color};
                color: white;
                border: 1px solid transparent;
                border-radius: 8px;
                padding: 10px 16px;
                font-weight: 600;
            }}
            QPushButton:hover {{ border-color: rgba(255, 255, 255, 0.25); }}
        """)
        btn.clicked.connect(lambda _c=False, u=url: self._abrir_url(u))
        return btn

    def _abrir_url(self, url: str) -> None:
        QDesktopServices.openUrl(QUrl(url))

    def _abrir_docs(self) -> None:
        self._abrir_url(_REPO + "#readme")

    def _abrir_datos(self) -> None:
        carpeta = str(Paths.BASE)
        if sys.platform == "win32":
            subprocess.Popen(["explorer", carpeta])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", carpeta])
        else:
            subprocess.Popen(["xdg-open", carpeta])

    def _copiar_info(self) -> None:
        QGuiApplication.clipboard().setText(self.info_text())
        sender = self.sender()
        if isinstance(sender, QPushButton):
            original = sender.text()
            sender.setText("  ¡Copiado!")
            QTimer.singleShot(1800, lambda: sender.setText(original))

    def _cargar_componentes(self) -> None:
        from importlib import metadata

        def _v(pkg: str) -> str:
            try:
                return metadata.version(pkg)
            except metadata.PackageNotFoundError:
                return "no instalado"

        versiones = {
            "Sistema":    f"{platform.system()} {platform.release()}",
            "Python":     sys.version.split()[0],
            "Qt":         f"{_v('PySide6')} · Qt {qVersion()}",
            "SQLAlchemy": _v("sqlalchemy"),
            "FastAPI":    _v("fastapi"),
        }
        for k, v in versiones.items():
            if k in self._component_labels:
                self._component_labels[k].setText(v)
