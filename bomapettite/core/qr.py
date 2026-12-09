"""Generación de QR por mesa con leyenda opcional (nombre + URL)."""

from __future__ import annotations

import logging
from pathlib import Path

from bomapettite.config import Paths

log = logging.getLogger(__name__)

# Footer estilo dark para que el PNG se vea bien pegado en la mesa
_BG_FOOTER = (26, 26, 46)        # #1a1a2e
_FG_TITLE = (255, 255, 255)
_FG_URL = (189, 195, 199)        # #bdc3c7


def url_carta(ip: str, puerto: int, mesa_id: int) -> str:
    return f"http://{ip}:{puerto}/?mesa={mesa_id}"


def generar_qr_mesa(
    numero: int,
    url: str,
    nombre: str | None = None,
    salida: Path | None = None,
) -> Path:
    """Genera PNG del QR. Si se pasa `nombre`, añade leyenda debajo.

    Devuelve la ruta del PNG generado.
    """
    try:
        import qrcode
    except ImportError as exc:
        raise RuntimeError("Falta 'qrcode' (pip install 'qrcode[pil]')") from exc

    Paths.ensure()
    salida = salida or Paths.QR / f"mesa_{numero:03d}.png"

    qr = qrcode.QRCode(
        version=None,                                # auto (make(fit=True))
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img_qr = qr.make_image(fill_color="black", back_color="white").convert("RGB")

    if not nombre:
        img_qr.save(str(salida), quality=95)
        log.info("QR generado: %s -> %s", url, salida)
        return salida

    try:
        from PIL import Image, ImageDraw
    except ImportError as exc:
        raise RuntimeError("Falta 'Pillow' para QR con leyenda") from exc

    w, h = img_qr.size
    footer = 96
    img = Image.new("RGB", (w, h + footer), _BG_FOOTER)
    img.paste(img_qr, (0, 0))

    draw = ImageDraw.Draw(img)
    _text_center(draw, nombre, w, h + 14,
                 fill=_FG_TITLE, font=_load_font(bold=True, size=34))
    _text_center(draw, url, w, h + 58,
                 fill=_FG_URL, font=_load_font(bold=False, size=14))

    img.save(str(salida), quality=95)
    log.info("QR generado: %s -> %s", url, salida)
    return salida


def _load_font(bold: bool, size: int):
    """Intenta DejaVu → Helvetica → Arial → default (en ese orden)."""
    from PIL import ImageFont

    filename = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    candidates = [
        Path("/usr/share/fonts/truetype/dejavu") / filename,
        Path("/usr/share/fonts/TTF") / filename,
        Path("/System/Library/Fonts/Helvetica.ttc"),
        Path("C:/Windows/Fonts") / ("arialbd.ttf" if bold else "arial.ttf"),
    ]
    for path in candidates:
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size)
            except OSError:
                continue
    return ImageFont.load_default()


def _text_center(draw, text: str, canvas_w: int, y: int, fill, font) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    draw.text(((canvas_w - tw) / 2, y), text, fill=fill, font=font)
