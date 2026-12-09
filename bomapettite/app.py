"""Arranque de la aplicación: logging, tema, ventana principal."""

from __future__ import annotations

import logging
import sys


def setup_logging() -> None:
    from bomapettite.config import Paths

    Paths.ensure()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(Paths.LOG_FILE, encoding="utf-8"),
        ],
    )


def main() -> int:
    setup_logging()
    log = logging.getLogger("bomapettite")
    try:
        from PySide6.QtWidgets import QApplication

        from bomapettite.config import Settings
        from bomapettite.ui import icons
        from bomapettite.ui.main_window import MainWindow
        from bomapettite.ui.theme import apply_theme
    except ImportError as exc:
        log.error("Falta PySide6 u otra dependencia: %s", exc)
        return 1

    # Cargar settings ANTES de crear la ventana para aplicar el font_size
    settings = Settings.load()

    app = QApplication(sys.argv)
    app.setApplicationName("BomApettite")
    app.setOrganizationName("Dragoland")
    # Logo de la app: se propaga a TODAS las ventanas y diálogos
    app.setWindowIcon(icons.app_icon())
    apply_theme(app, settings.font_size)

    window = MainWindow()
    window.show()
    log.info("BomApettite iniciado")
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
