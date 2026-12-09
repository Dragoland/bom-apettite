"""Sonidos de notificación con degradación elegante.

Estrategia (en orden):
1. QSoundEffect con el archivo `assets/sounds/<nombre>.*` (pre-cargado al inicio).
2. QApplication.beep() si QtMultimedia falla o el archivo no existe.
3. Bell de terminal (\\a) si todo lo anterior falla.

FIX (v3.1): preload_sounds() carga los archivos en el arranque de la app
para que el PRIMER sonido suene (antes se perdía por race setSource→play).
Además se comprueba status() == Error antes de play() para detectar
backend de audio caído silenciosamente.
"""

from __future__ import annotations

import glob
import logging
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PySide6.QtMultimedia import QSoundEffect

log = logging.getLogger(__name__)

_SOUND_CACHE: dict[str, "QSoundEffect | None"] = {}

# Orden de preferencia por compatibilidad con QtMultimedia:
# wav es el más portable (PCM sin decoder adicional)
_FORMAT_PRIORITY = {".wav": 0, ".ogg": 1, ".flac": 2, ".mp3": 3}


def _find_file(key: str) -> Path | None:
    """Busca `assets/sounds/<key>.*` ordenando por prioridad de formato."""
    from bomapettite.config import Paths

    matches = glob.glob(str(Paths.SOUNDS / f"{key}.*"))
    if not matches:
        return None
    matches.sort(key=lambda p: _FORMAT_PRIORITY.get(Path(p).suffix.lower(), 99))
    return Path(matches[0])


def _load_effect(key: str) -> "QSoundEffect | None":
    """Carga (o devuelve desde cache) un QSoundEffect listo para reproducir."""
    if key in _SOUND_CACHE:
        return _SOUND_CACHE[key]

    path = _find_file(key)
    if path is None:
        log.info("Sin archivo de sonido para '%s' (assets/sounds/%s.*)", key, key)
        _SOUND_CACHE[key] = None
        return None

    try:
        from PySide6.QtCore import QUrl
        from PySide6.QtMultimedia import QSoundEffect
    except ImportError as exc:
        log.warning("QtMultimedia no disponible (%s); usando beep", exc)
        _SOUND_CACHE[key] = None
        return None

    try:
        eff = QSoundEffect()
        eff.setSource(QUrl.fromLocalFile(str(path)))
        eff.setVolume(0.9)
        eff.setLoopCount(1)
    except Exception as exc:
        log.warning("No se pudo crear QSoundEffect para %s: %s", key, exc)
        _SOUND_CACHE[key] = None
        return None

    _SOUND_CACHE[key] = eff
    log.info("Sonido '%s' registrado desde %s", key, path.name)
    return eff


def preload_sounds() -> None:
    """Pre-carga los sonidos. Llamar UNA VEZ tras crear QApplication.

    Sin esto, el primer `play()` de la sesión es no-op (race setSource→play).
    """
    _load_effect("new_order")
    _load_effect("pedido_listo")


def _reproducir(key: str) -> bool:
    """Intenta reproducir el sonido. Devuelve True si efectivamente sonó."""
    eff = _load_effect(key)
    if eff is None:
        return False

    try:
        from PySide6.QtMultimedia import QSoundEffect
        # status Error = el archivo no se pudo cargar (formato no soportado,
        # backend de audio caído, PulseAudio/PipeWire ausente en Linux…)
        if eff.status() == QSoundEffect.Status.Error:
            log.debug("QSoundEffect en estado Error para '%s'", key)
            return False
        eff.play()
        return True
    except Exception as exc:
        log.debug("play() falló para '%s': %s", key, exc)
        return False


def _beep() -> None:
    """Fallback: beep del sistema o bell de terminal."""
    try:
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance()
        if app is not None:
            app.beep()
            return
    except Exception:
        pass
    print("\a", end="", flush=True)


def play_new_order() -> None:
    """Reproduce assets/sounds/new_order.*; cae a beep si falla."""
    if not _reproducir("new_order"):
        _beep()


def play_pedido_listo() -> None:
    """Reproduce assets/sounds/pedido_listo.*; cae a beep si falla."""
    if not _reproducir("pedido_listo"):
        _beep()
