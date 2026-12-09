"""Iconos unificados con QtAwesome (Font Awesome 5 Free) + logo de la app.

Uso:
    from bomapettite.ui import icons
    boton.setIcon(icons.icon("add"))
    icono_color = icons.pixmap("check", "#7fae87", 24)

    # Logo de la app (para header, tray, about)
    window.setWindowIcon(icons.app_icon())
    label.setPixmap(icons.app_logo_pixmap(48))
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QApplication, QStyle

try:
    import qtawesome as qta  # type: ignore
    _HAS_QTA = True
except ImportError:
    _HAS_QTA = False

# Alias semántico → nombre real de Font Awesome
ALIASES: dict[str, str] = {
    # Navegación
    "menu": "fa5s.book-open",
    "orders": "fa5s.clipboard-list",
    "tables": "fa5s.chair",
    "dashboard": "fa5s.chart-bar",
    "reports": "fa5s.file-invoice",
    "settings": "fa5s.cog",
    # Acciones
    "add": "fa5s.plus",
    "edit": "fa5s.pen",
    "delete": "fa5s.trash-alt",
    "view": "fa5s.eye",
    "refresh": "fa5s.sync-alt",
    "search": "fa5s.search",
    "print": "fa5s.print",
    "save": "fa5s.save",
    "test": "fa5s.vial",
    "cancel": "fa5s.ban",
    "close": "fa5s.times",
    # Dominio
    "qr": "fa5s.qrcode",
    "money": "fa5s.money-bill-wave",
    "check": "fa5s.check",
    "check-double": "fa5s.check-double",
    "chef": "fa5s.utensils",
    "hourglass": "fa5s.hourglass-half",
    "clock": "fa5s.clock",
    "box": "fa5s.box",
    "trophy": "fa5s.trophy",
    "receipt": "fa5s.receipt",
    "arrow-right": "fa5s.arrow-right",
    "notes": "fa5s.sticky-note",
    "camera": "fa5s.camera",
    "image": "fa5s.image",
    "printer": "fa5s.print",
    "cart": "fa5s.shopping-cart",
    "user": "fa5s.user",
    # Redes sociales y web
    "github": "fa5b.github",
    "telegram": "fa5b.telegram",
    "globe": "fa5s.globe",
    "code": "fa5s.code",
    "utensils": "fa5s.utensils",
    # Estado vacío
    "empty-list": "fa5s.clipboard-list",
    "empty-inbox": "fa5s.inbox",
}

_FALLBACK = {
    "add": QStyle.StandardPixmap.SP_FileDialogNewFolder,
    "delete": QStyle.StandardPixmap.SP_TrashIcon,
    "edit": QStyle.StandardPixmap.SP_FileDialogDetailedView,
    "refresh": QStyle.StandardPixmap.SP_BrowserReload,
    "settings": QStyle.StandardPixmap.SP_FileDialogInfoView,
    "save": QStyle.StandardPixmap.SP_DialogSaveButton,
    "search": QStyle.StandardPixmap.SP_FileDialogContentsView,
    "print": QStyle.StandardPixmap.SP_FileDialogDetailedView,
}

# ── Logo de la app ─────────────────────────────────────────────────────────
# El usuario puede poner el archivo con distintos nombres y extensiones;
# los probamos en orden. La primera coincidencia gana.
_APP_ASSETS = Path(__file__).resolve().parent.parent / "assets"
_APP_LOGO_NAMES = (
    "Logo.png", "Logo.PNG", "logo.png",       # caso preferido
    "Logo.jpg", "logo.jpg",
    "Logo.svg", "logo.svg",
    "Logo.webp", "logo.webp",
    "icon.png",                                # si solo tiene el icono
)

# Fallback a QtAwesome cuando no hay archivo
_APP_LOGO_FALLBACK_ALIAS = "utensils"
_APP_LOGO_FALLBACK_COLOR = "#1793d1"


def icon(name: str, color: str = "#ece7df") -> QIcon:
    """Devuelve un QIcon para el alias dado."""
    if not _HAS_QTA:
        return _fallback(name)
    key = ALIASES.get(name, name)
    try:
        return qta.icon(key, color=color)
    except Exception:
        return _fallback(name)


def pixmap(name: str, color: str = "#ece7df", size: int = 24) -> QPixmap:
    """Devuelve un QPixmap para usar en QLabel."""
    return icon(name, color).pixmap(QSize(size, size))


def _fallback(name: str) -> QIcon:
    app = QApplication.instance()
    style = app.style() if app else QApplication.style()
    sp = _FALLBACK.get(name, QStyle.StandardPixmap.SP_MessageBoxInformation)
    return style.standardIcon(sp)


# ── Logo de la app (header, tray, about) ───────────────────────────────────

def app_logo_path() -> Path | None:
    """Devuelve la ruta al Logo.png de la app, o None si no existe."""
    for name in _APP_LOGO_NAMES:
        candidate = _APP_ASSETS / name
        if candidate.exists():
            return candidate
    return None


def app_logo_pixmap(size: int = 64) -> QPixmap:
    """Logo de la app escalado a `size`×`size`. Cae al icono QtAwesome si falta."""
    path = app_logo_path()
    if path is not None:
        pix = QPixmap(str(path))
        if not pix.isNull():
            return pix.scaled(
                size, size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
    return pixmap(_APP_LOGO_FALLBACK_ALIAS, _APP_LOGO_FALLBACK_COLOR, size)


def app_icon() -> QIcon:
    """QIcon del logo de la app. Úsalo para `setWindowIcon` / tray / dialogs."""
    path = app_logo_path()
    if path is not None:
        return QIcon(str(path))
    return icon(_APP_LOGO_FALLBACK_ALIAS, _APP_LOGO_FALLBACK_COLOR)
