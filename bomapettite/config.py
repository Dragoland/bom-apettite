"""Rutas, ajustes del local y utilidades de persistencia."""

from __future__ import annotations

import json
import logging
import os
import socket
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

APP_NAME = "BomApettite"

MONEDAS: tuple[str, ...] = ("$", "€", "CUP")

COLORES: dict[str, str] = {
    # Clásicos (el default es Arch Azul)
    "Arch Azul": "#1793d1",
    "Coral": "#e94560",
    "Morado": "#8e44ad",
    # Elegantes
    "Oro Cálido": "#c9a961",
    "Cobre": "#b87333",
    "Terracota": "#b8613e",
    "Burdeos": "#7a1c2f",
    "Verde Bosque": "#3a5a40",
    "Azul Noche": "#1e3a5f",
}

ESTADOS_PEDIDO: tuple[str, ...] = (
    "pendiente", "preparando", "listo", "entregado", "cancelado"
)

ESTADO_SIGUIENTE: dict[str, str] = {
    "pendiente": "preparando",
    "preparando": "listo",
    "listo": "entregado",
}


def _app_dir() -> Path:
    override = os.environ.get("BOMAPETTITE_DATA_DIR")
    if override:
        return Path(override)
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        root = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
        return root / APP_NAME
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_NAME
    return Path.home() / ".config" / "bomapettite"


class Paths:
    BASE = _app_dir()
    ASSETS = BASE / "assets"
    SOUNDS = ASSETS / "sounds"
    QR = ASSETS / "qr_codes"
    IMAGES = ASSETS / "product_images"
    TICKETS = ASSETS / "tickets"
    EXPORTS = BASE / "exports"
    DB = BASE / "bomapettite.db"
    CONFIG_FILE = BASE / "config.json"
    LOGS = BASE / "logs"
    LOG_FILE = LOGS / "app.log"

    @classmethod
    def ensure(cls) -> None:
        for folder in (
            cls.BASE, cls.ASSETS, cls.SOUNDS, cls.QR, cls.IMAGES,
            cls.TICKETS, cls.EXPORTS, cls.LOGS,
        ):
            folder.mkdir(parents=True, exist_ok=True)


def read_json(path: Path, default: Any) -> Any:
    try:
        if path.exists():
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        log.warning("No se pudo leer %s: %s", path, exc)
    return default


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    tmp.replace(path)


def _clamp(value: Any, low: int, high: int, default: int) -> int:
    try:
        return min(max(int(value), low), high)
    except (TypeError, ValueError):
        return default


def _money(value: Any, default: float = 0.0) -> float:
    try:
        return max(0.0, round(float(value), 2))
    except (TypeError, ValueError):
        return default


def detect_local_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(1.5)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
    except OSError:
        pass
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass
    log.warning("No se pudo detectar IP local; usando 127.0.0.1")
    return "127.0.0.1"


@dataclass
class Settings:
    nombre_local: str = "BomApettite"
    eslogan: str = ""
    direccion: str = ""
    telefono_fijo: str = ""
    telefono_movil: str = ""
    email: str = ""
    facebook: str = ""
    instagram: str = ""
    youtube: str = ""
    twitter: str = ""
    moneda: str = "$"
    impuesto: float = 0.0
    propina_sugerida: str = "10%"
    tiempo_estimado: int = 20
    color_primario: str = COLORES["Arch Azul"]   # ← default azul Arch
    mensaje_bienvenida: str = ""
    logo_path: str = ""
    puerto: int = 8000
    sonidos: bool = True
    notificaciones: bool = True
    auto_polling: bool = True
    intervalo_pedidos: int = 3
    window_size: list[int] = field(default_factory=lambda: [1280, 860])
    last_tab: int = 0

    # UI
    font_size: int = 13

    # Impresora térmica
    impresora_tipo: str = "ninguna"
    impresora_ip: str = ""
    impresora_puerto: int = 9100
    impresora_vendor: int = 0
    impresora_product: int = 0
    impresora_cups: str = ""
    auto_imprimir_cocina: bool = True
    auto_imprimir_cliente: bool = False

    def __post_init__(self) -> None:
        self.nombre_local = str(self.nombre_local).strip() or "BomApettite"
        if self.moneda not in MONEDAS:
            self.moneda = "$"
        self.impuesto = min(_money(self.impuesto), 100.0)
        self.tiempo_estimado = _clamp(self.tiempo_estimado, 1, 180, 20)
        self.puerto = _clamp(self.puerto, 1024, 65535, 8000)
        self.intervalo_pedidos = _clamp(self.intervalo_pedidos, 1, 30, 3)
        self.font_size = _clamp(self.font_size, 10, 20, 13)
        match = next(
            (h for h in COLORES.values() if str(self.color_primario).lower() == h), None
        )
        # Fallback: si el color guardado no es válido, volver a Arch Azul
        self.color_primario = match or COLORES["Arch Azul"]
        size = (
            list(self.window_size)
            if isinstance(self.window_size, (list, tuple)) and len(self.window_size) == 2
            else [1280, 860]
        )
        self.window_size = [
            _clamp(size[0], 900, 10000, 1280),
            _clamp(size[1], 600, 10000, 860),
        ]
        self.last_tab = _clamp(self.last_tab, 0, 6, 0)

        for name in (
            "sonidos", "notificaciones", "auto_polling",
            "auto_imprimir_cocina", "auto_imprimir_cliente",
        ):
            setattr(self, name, bool(getattr(self, name)))

        self.logo_path = str(self.logo_path).strip()
        if self.logo_path and not Path(self.logo_path).exists():
            log.info("logo_path %s no existe; se limpia", self.logo_path)
            self.logo_path = ""

        if self.impresora_tipo not in ("ninguna", "usb", "network", "cups"):
            self.impresora_tipo = "ninguna"
        self.impresora_ip = str(self.impresora_ip).strip()
        self.impresora_puerto = _clamp(self.impresora_puerto, 1, 65535, 9100)
        self.impresora_vendor = _clamp(self.impresora_vendor, 0, 0xFFFF, 0)
        self.impresora_product = _clamp(self.impresora_product, 0, 0xFFFF, 0)
        self.impresora_cups = str(self.impresora_cups).strip()

    @classmethod
    def load(cls) -> "Settings":
        data = read_json(Paths.CONFIG_FILE, {})
        if not isinstance(data, dict):
            data = {}
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})

    def save(self) -> None:
        write_json(Paths.CONFIG_FILE, asdict(self))

    def public_dict(self) -> dict[str, Any]:
        logo_ok = bool(self.logo_path) and Path(self.logo_path).exists()
        return {
            "nombre_local": self.nombre_local,
            "eslogan": self.eslogan,
            "direccion": self.direccion,
            "telefono_fijo": self.telefono_fijo,
            "telefono_movil": self.telefono_movil,
            "email": self.email,
            "facebook": self.facebook,
            "instagram": self.instagram,
            "youtube": self.youtube,
            "twitter": self.twitter,
            "moneda": self.moneda,
            "impuesto": self.impuesto,
            "propina_sugerida": self.propina_sugerida,
            "tiempo_estimado": self.tiempo_estimado,
            "color_primario": self.color_primario,
            "mensaje_bienvenida": self.mensaje_bienvenida,
            "logo_url": "/logo" if logo_ok else None,
        }
