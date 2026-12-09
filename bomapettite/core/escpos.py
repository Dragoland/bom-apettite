"""Impresión térmica ESC/POS con doble backend.

Estrategia:
1. Si `python-escpos` está instalado y hay impresora USB/network configurada:
   envía el texto con comandos ESC/POS (init, corte, etc.).
2. Si no hay `python-escpos` o falla: usa `lp` (CUPS) si está disponible.
3. Si tampoco: guarda el ticket en disco (comportamiento actual) y avisa.

Configuración en Settings:
- `impresora_tipo`: "ninguna" | "usb" | "network" | "cups"
- `impresora_ip`, `impresora_puerto`: para tipo "network" (default 9100)
- `impresora_vendor`, `impresora_product`: para tipo "usb" (VID:PID hex)
- `impresora_cups`: nombre de cola CUPS (vacío = default)
"""

from __future__ import annotations

import logging
import subprocess
import sys
from dataclasses import dataclass

log = logging.getLogger(__name__)


@dataclass
class PrinterConfig:
    tipo: str = "ninguna"
    ip: str = ""
    puerto: int = 9100
    vendor_id: int = 0
    product_id: int = 0
    nombre_cups: str = ""

    @classmethod
    def from_settings(cls, s) -> "PrinterConfig":
        return cls(
            tipo=getattr(s, "impresora_tipo", "ninguna"),
            ip=getattr(s, "impresora_ip", ""),
            puerto=getattr(s, "impresora_puerto", 9100),
            vendor_id=getattr(s, "impresora_vendor", 0),
            product_id=getattr(s, "impresora_product", 0),
            nombre_cups=getattr(s, "impresora_cups", ""),
        )


def imprimir(config: PrinterConfig, contenido: str) -> tuple[bool, str]:
    """Envía `contenido` (texto plano de 42 columnas) a la impresora.

    Devuelve (ok, mensaje_para_el_usuario).
    """
    if not contenido or not contenido.strip():
        return False, "Ticket vacío"

    if config.tipo in ("network", "usb"):
        return _imprimir_escpos(config, contenido)

    if config.tipo == "cups":
        return _imprimir_cups(contenido, config.nombre_cups)

    return False, "No hay impresora configurada (Configuración → Impresora)"


def _imprimir_escpos(config: PrinterConfig, contenido: str) -> tuple[bool, str]:
    """Envío directo con python-escpos (USB o network)."""
    try:
        from escpos.printer import Network, Usb
    except ImportError:
        return False, (
            "python-escpos no instalado. Instala con: "
            "pip install 'python-escpos' (y 'pyusb' para USB)"
        )

    printer = None
    try:
        if config.tipo == "network":
            if not config.ip:
                return False, "Falta IP de la impresora"
            printer = Network(config.ip, port=config.puerto, timeout=3)
        elif config.tipo == "usb":
            if not config.vendor_id or not config.product_id:
                return False, "Falta vendor_id/product_id para USB"
            printer = Usb(config.vendor_id, config.product_id, timeout=0)
    except Exception as exc:
        log.exception("No se pudo conectar a la impresora")
        return False, f"No se pudo conectar a la impresora: {exc}"

    if printer is None:
        return False, "Configuración de impresora inválida"

    try:
        # ESC/POS: el texto plano de 42 columnas ya viene formateado.
        # Algunas impresoras necesitan init explícito.
        printer._raw(b"\x1b@")               # ESC @ — inicializar
        printer.text(contenido)
        printer.text("\n\n\n")
        try:
            printer.cut()
        except Exception as exc:
            log.debug("Cut no soportado: %s", exc)
        return True, "Ticket impreso"
    except Exception as exc:
        log.exception("Error imprimiendo (ESC/POS)")
        return False, f"Error ESC/POS: {exc}"
    finally:
        try:
            printer.close()
        except Exception:
            pass


def _imprimir_cups(contenido: str, nombre_cola: str = "") -> tuple[bool, str]:
    """Fallback: envía texto plano a CUPS mediante `lp`."""
    if sys.platform == "win32":
        return _imprimir_windows(contenido)

    cmd = ["lp"]
    if nombre_cola:
        cmd += ["-d", nombre_cola]
    cmd += ["-"]

    try:
        proc = subprocess.run(
            cmd,
            input=contenido.encode("utf-8"),
            capture_output=True,
            timeout=10,
        )
        if proc.returncode == 0:
            return True, "Enviado a CUPS"
        return False, proc.stderr.decode("utf-8", errors="replace")[:200]
    except FileNotFoundError:
        return False, (
            "El comando `lp` no está disponible. "
            "Instala CUPS: sudo apt install cups-client"
        )
    except subprocess.TimeoutExpired:
        return False, "Timeout al imprimir con lp"
    except Exception as exc:
        return False, f"Error al imprimir: {exc}"


def _imprimir_windows(contenido: str) -> tuple[bool, str]:
    """Fallback Windows: escribe a un archivo temp y lo manda a la impresora default."""
    import os
    import tempfile

    try:
        fd, ruta = tempfile.mkstemp(suffix=".txt", prefix="ticket_")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(contenido)
        # `notepad /p` imprime a la predeterminada
        subprocess.run(
            ["notepad", "/p", ruta],
            timeout=10,
            check=False,
        )
        return True, "Enviado a impresora predeterminada (Windows)"
    except Exception as exc:
        return False, f"Error en Windows: {exc}"


def autodetectar_usb() -> list[dict]:
    """Lista impresoras USB detectadas (heurística por clase/VID:PID)."""
    try:
        import usb.core as usb_core
    except ImportError:
        return []

    # VID:PID de impresoras térmicas comunes
    known = {
        (0x0416, 0x5011): "Thermal genérica",
        (0x1FC9, 0x2016): "Xprinter",
        (0x04B8, 0x0E15): "Epson TM",
        (0x0519, 0x0003): "Star Micronics",
        (0x1504, 0x0006): "Bixolon",
    }

    found: list[dict] = []
    try:
        for dev in usb_core.find(find_all=True):
            try:
                vid, pid = dev.idVendor, dev.idProduct
                if (vid, pid) in known:
                    found.append({
                        "vendor_id": vid,
                        "product_id": pid,
                        "descripcion": known[(vid, pid)],
                        "bus": dev.bus,
                        "address": dev.address,
                    })
            except (ValueError, NotImplementedError):
                continue
    except Exception as exc:
        log.debug("USB scan: %s", exc)
    return found
