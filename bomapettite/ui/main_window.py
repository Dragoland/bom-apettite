"""Ventana principal: cabecera, pestañas, barra de estado y servidor embebido."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt, QThread, QTimer, Signal
from PySide6.QtGui import QAction, QCloseEvent, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QMainWindow, QMenu,
    QMessageBox, QPushButton, QSystemTrayIcon, QTabWidget, QVBoxLayout,
    QWidget,
)

from bomapettite import __version__
from bomapettite.config import Paths, Settings, detect_local_ip
from bomapettite.core.db import init_db
from bomapettite.core.notify import notify
from bomapettite.core.sounds import play_new_order, preload_sounds
from bomapettite.ui import icons
from bomapettite.ui.tabs.configuracion import ConfiguracionTab
from bomapettite.ui.tabs.dashboard import DashboardTab
from bomapettite.ui.tabs.menu import MenuTab
from bomapettite.ui.tabs.mesas import MesasTab
from bomapettite.ui.tabs.pedidos import PedidosTab
from bomapettite.ui.tabs.reportes import ReportesTab

log = logging.getLogger(__name__)


class ServidorThread(QThread):
    iniciado = Signal()
    caido = Signal(str)

    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self._settings = settings
        self._server = None

    def run(self) -> None:
        try:
            from bomapettite.core.server.app import crear_servidor

            self._server = crear_servidor(self._settings)

            original_startup = self._server.startup
            thread_ref = self

            async def startup_wrapper(*args, **kwargs):
                await original_startup(*args, **kwargs)
                thread_ref.iniciado.emit()

            self._server.startup = startup_wrapper
            self._server.run()
        except Exception as exc:
            log.error("Servidor: %s", exc)
            self.caido.emit(str(exc))

    def stop_gracefully(self, timeout_ms: int = 5000) -> bool:
        if self._server is not None:
            try:
                self._server.should_exit = True
            except Exception as exc:
                log.warning("No se pudo pedir should_exit: %s", exc)
        if self.wait(timeout_ms):
            return True
        log.error("Servidor no se detuvo en %dms (continuando)", timeout_ms)
        return False


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.settings = Settings.load()
        Paths.ensure()
        init_db()

        self.setWindowTitle(f"BomApettite {__version__} — Panel de Control")
        # Logo de la app también en la barra de título / alt-tab
        self.setWindowIcon(icons.app_icon())
        self.resize(*self.settings.window_size)
        self.setMinimumSize(1024, 680)
        self.ip_local = detect_local_ip()

        self._servidor_thread: ServidorThread | None = None
        self._tray: QSystemTrayIcon | None = None

        self._pedidos = PedidosTab(self.settings)
        self._mesas = MesasTab(self.settings)
        self._menu_tab = MenuTab(self.settings)
        self._dashboard = DashboardTab(self.settings)
        self._reportes = ReportesTab(self.settings)
        self._config = ConfiguracionTab(self.settings)

        self._tabs = QTabWidget()
        self._tabs.addTab(
            self._pedidos, icons.icon("orders", "#37a9e4"), "Pedidos"
        )
        self._tabs.addTab(
            self._mesas, icons.icon("tables", "#37a9e4"), "Mesas y QR"
        )
        self._tabs.addTab(
            self._menu_tab, icons.icon("menu", "#37a9e4"), "Menú"
        )
        self._tabs.addTab(
            self._dashboard, icons.icon("dashboard", "#7fae87"), "Dashboard"
        )
        self._tabs.addTab(
            self._reportes, icons.icon("reports", "#37a9e4"), "Reportes"
        )
        self._tabs.addTab(
            self._config, icons.icon("settings", "#7b8a9d"), "Configuración"
        )
        self._tabs.setCurrentIndex(min(self.settings.last_tab, self._tabs.count() - 1))

        central = QWidget()
        column = QVBoxLayout(central)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        column.addWidget(self._build_header())
        column.addWidget(self._tabs, 1)
        self.setCentralWidget(central)

        self._build_menus()
        self._setup_statusbar()
        self._setup_tray()
        self._connect_signals()

        preload_sounds()
        QTimer.singleShot(300, self.iniciar_servidor)

    # ---------- UI ----------

    def _build_header(self) -> QFrame:
        header = QFrame()
        header.setObjectName("header")
        row = QHBoxLayout(header)
        row.setContentsMargins(18, 10, 18, 10)
        row.setSpacing(12)

        # Logo de la app (32×32). Cae al icono QtAwesome si falta Logo.png.
        logo = QLabel()
        logo.setFixedSize(32, 32)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setPixmap(icons.app_logo_pixmap(32))
        logo.setStyleSheet("background: transparent;")
        row.addWidget(logo)

        brand = QLabel("BomApettite")
        brand.setObjectName("brand")
        version = QLabel(f"v{__version__}")
        version.setObjectName("muted")

        self._server_label = QLabel("● Servidor detenido")
        self._server_label.setObjectName("serverOff")

        self._btn_server = QPushButton("INICIAR SERVIDOR")
        self._btn_server.setObjectName("primary")
        self._btn_server.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_server.clicked.connect(self.toggle_servidor)

        about = QPushButton("Acerca de")
        about.setObjectName("link")
        about.setCursor(Qt.CursorShape.PointingHandCursor)
        about.clicked.connect(self._acerca_de)

        row.addWidget(brand)
        row.addWidget(version)
        row.addWidget(self._server_label)
        row.addStretch(1)
        row.addWidget(self._btn_server)
        row.addWidget(about)
        return header

    def _add_action(
        self, menu: QMenu, text: str, slot: Callable[[], object], shortcut: str = ""
    ) -> QAction:
        action = QAction(text, self)
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
        action.triggered.connect(lambda _checked=False: slot())
        menu.addAction(action)
        return action

    def _build_menus(self) -> None:
        bar = self.menuBar()
        m_archivo = bar.addMenu("&Archivo")
        self._add_action(
            m_archivo, "Exportar reporte de hoy…",
            self._reportes.exportar_hoy, "Ctrl+E",
        )
        m_archivo.addSeparator()
        self._add_action(m_archivo, "Salir", self.close, "Ctrl+Q")

        m_servidor = bar.addMenu("&Servidor")
        self._add_action(
            m_servidor, "Iniciar / Detener", self.toggle_servidor, "Ctrl+Shift+S",
        )
        self._add_action(
            m_servidor, "Abrir carta en navegador", self._abrir_carta, "Ctrl+W",
        )
        m_servidor.addSeparator()
        self._add_action(m_servidor, "Abrir carpeta de datos", self._abrir_datos)

        m_ver = bar.addMenu("&Ver")
        for index, title in enumerate(
            ("Pedidos", "Mesas y QR", "Menú", "Dashboard", "Reportes", "Configuración"),
            start=1,
        ):
            self._add_action(
                m_ver, title,
                lambda i=index - 1: self._tabs.setCurrentIndex(i),
                f"Ctrl+{index}",
            )

        m_ayuda = bar.addMenu("A&yuda")
        self._add_action(m_ayuda, "Documentación", self._ver_docs, "F1")
        m_ayuda.addSeparator()
        self._add_action(m_ayuda, "Acerca de BomApettite", self._acerca_de)

    def _setup_statusbar(self) -> None:
        self._status_server = QLabel()
        self._status_pendientes = QLabel()
        self.statusBar().addPermanentWidget(self._status_pendientes)
        self.statusBar().addPermanentWidget(self._status_server)
        self._update_statusbar()
        self._poll = QTimer(self)
        self._poll.timeout.connect(self._update_statusbar)
        self._poll.start(2000)

    def _setup_tray(self) -> None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self._tray = QSystemTrayIcon(self)
        self._tray.setToolTip("BomApettite")
        self._tray.setIcon(icons.app_icon())
        menu = QMenu()
        self._add_action(menu, "Mostrar", self.showNormal)
        self._add_action(menu, "Iniciar / Detener servidor", self.toggle_servidor)
        menu.addSeparator()
        self._add_action(menu, "Salir", self.close)
        self._tray.setContextMenu(menu)
        self._tray.show()

    def _connect_signals(self) -> None:
        self._pedidos.nuevo_pedido.connect(self._on_nuevo_pedido)
        self._pedidos.mensaje.connect(self._on_mensaje)
        self._mesas.mensaje.connect(self._on_mensaje)
        self._menu_tab.mensaje.connect(self._on_mensaje)
        self._dashboard.mensaje.connect(self._on_mensaje)
        self._reportes.mensaje.connect(self._on_mensaje)
        self._config.settings_saved.connect(self._on_settings_saved)

    # ---------- servidor ----------

    def iniciar_servidor(self) -> None:
        if self._servidor_thread is not None and self._servidor_thread.isRunning():
            return
        self._servidor_thread = ServidorThread(self.settings)
        self._servidor_thread.caido.connect(self._on_servidor_caido)
        self._servidor_thread.iniciado.connect(self._on_servidor_iniciado)
        self._servidor_thread.start()
        self._set_server_label("● Iniciando…", "serverOff")
        self._btn_server.setText("DETENER SERVIDOR")

    def _on_servidor_iniciado(self) -> None:
        self._set_server_label("● Servidor activo", "serverOn")
        self.statusBar().showMessage(
            f"Servidor en http://{self.ip_local}:{self.settings.puerto}", 8000
        )
        self._update_statusbar()

    def _on_servidor_caido(self, error: str) -> None:
        self._servidor_thread = None
        self._set_server_label("● Servidor caído", "serverError")
        self._btn_server.setText("REINICIAR SERVIDOR")
        QMessageBox.warning(self, "Servidor", f"El servidor se detuvo:\n{error}")
        self._update_statusbar()

    def detener_servidor(self) -> None:
        if self._servidor_thread is None:
            return
        self._servidor_thread.stop_gracefully()
        self._servidor_thread = None
        self._set_server_label("● Servidor detenido", "serverOff")
        self._btn_server.setText("INICIAR SERVIDOR")
        self._update_statusbar()

    def toggle_servidor(self) -> None:
        if self._servidor_thread is not None and self._servidor_thread.isRunning():
            self.detener_servidor()
        else:
            self.iniciar_servidor()

    def _set_server_label(self, texto: str, obj_name: str) -> None:
        self._server_label.setText(texto)
        self._server_label.setObjectName(obj_name)
        self._server_label.style().unpolish(self._server_label)
        self._server_label.style().polish(self._server_label)

    def server_url(self) -> str:
        return f"http://{self.ip_local}:{self.settings.puerto}"

    # ---------- señales ----------

    def _on_nuevo_pedido(self, pedido_id: int, mesa: str) -> None:
        if self.settings.sonidos:
            play_new_order()
        if self.settings.notificaciones:
            notify(self._tray, "Nuevo pedido", f"#{pedido_id} · {mesa}")

    def _on_mensaje(self, texto: str) -> None:
        self.statusBar().showMessage(texto, 5000)

    def _on_settings_saved(self) -> None:
        from dataclasses import fields as _dc_fields

        new = Settings.load()
        for f in _dc_fields(Settings):
            setattr(self.settings, f.name, getattr(new, f.name))

        app = QApplication.instance()
        if app is not None:
            from bomapettite.ui.theme import apply_font_size
            apply_font_size(app, self.settings.font_size)

        for tab in (self._pedidos, self._mesas, self._menu_tab,
                    self._dashboard, self._reportes, self._config):
            if hasattr(tab, "actualizar_settings"):
                tab.actualizar_settings(self.settings)

        self.statusBar().showMessage(
            "Configuración guardada · refresca la web para ver los cambios", 5000,
        )

    def _update_statusbar(self) -> None:
        activo = self._servidor_thread is not None and self._servidor_thread.isRunning()
        self._status_server.setText(
            f"Servidor: {'● ' + self.server_url() if activo else '○ detenido'}"
        )
        self._status_pendientes.setText(f"Pendientes: {self._pedidos.contar_pendientes()}")

    # ---------- acciones ----------

    def _abrir_carta(self) -> None:
        import webbrowser
        webbrowser.open(self.server_url())

    def _abrir_datos(self) -> None:
        import subprocess
        import sys
        carpeta = str(Paths.BASE)
        if sys.platform == "win32":
            subprocess.Popen(["explorer", carpeta])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", carpeta])
        else:
            subprocess.Popen(["xdg-open", carpeta])

    def _ver_docs(self) -> None:
        QMessageBox.information(
            self, "Documentación",
            "Arquitectura y decisiones de diseño:\n"
            "https://github.com/Dragoland/bom-apettite",
        )

    def _acerca_de(self) -> None:
        from bomapettite.ui.dialogs.acerca_de import AcercaDeDialog

        AcercaDeDialog(self.settings, self).exec()

    # ---------- ciclo de vida ----------

    def closeEvent(self, event: QCloseEvent) -> None:
        activo = self._servidor_thread is not None and self._servidor_thread.isRunning()
        if activo:
            resp = QMessageBox.question(
                self, "Salir",
                "El servidor está activo. ¿Detenerlo y salir?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if resp != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self.detener_servidor()

        self.settings.window_size = [self.width(), self.height()]
        self.settings.last_tab = self._tabs.currentIndex()
        try:
            self.settings.save()
        except OSError as exc:
            log.warning("No se pudo guardar la configuración: %s", exc)

        if self._tray is not None:
            self._tray.hide()
        super().closeEvent(event)
