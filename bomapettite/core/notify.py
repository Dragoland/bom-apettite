"""Notificación de escritorio vía system tray (con degradación a log)."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PySide6.QtWidgets import QSystemTrayIcon

log = logging.getLogger(__name__)


def notify(
    tray: "QSystemTrayIcon | None",
    title: str,
    message: str,
    *,
    icon=None,
    ms: int = 4000,
) -> None:
    """Muestra notificación en bandeja; si no hay, deja rastro en log."""
    try:
        if tray is not None and tray.isVisible():
            tray.showMessage(title, message, icon or tray.icon(), ms)
            return
    except Exception as exc:  # pragma: no cover
        log.debug("Bandeja no disponible: %s", exc)
    log.info("[notificación] %s — %s", title, message)
