"""Servidor web embebido (FastAPI) para la carta digital en red local."""

from __future__ import annotations

import html
import logging
from pathlib import Path
from typing import Callable

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from bomapettite.config import Paths, Settings, detect_local_ip
from bomapettite.core.db import get_db_session
from bomapettite.core.models import DetallePedido, Mesa, Pedido, Producto

log = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).parent / "static"

_NO_CACHE = {
    "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
    "Pragma": "no-cache",
}


class ItemPedido(BaseModel):
    producto_id: int
    cantidad: int = Field(default=1, ge=1, le=99)


class NuevoPedido(BaseModel):
    items: list[ItemPedido] = Field(min_length=1)
    notas: str = ""


def create_app(get_settings: Callable[[], Settings]) -> FastAPI:
    app = FastAPI(title="BomApettite API", docs_url=None, redoc_url=None)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    Paths.ensure()

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    app.mount("/images", StaticFiles(directory=Paths.IMAGES), name="images")

    # ---------- LOGO ----------
    @app.get("/logo")
    async def get_logo():
        logo_path = get_settings().logo_path
        if not logo_path or not Path(logo_path).exists():
            raise HTTPException(404, "Logo no encontrado")
        suffix = Path(logo_path).suffix.lower()
        media = {
            ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".webp": "image/webp",
        }.get(suffix, "image/png")
        return FileResponse(
            logo_path, media_type=media,
            headers={"Cache-Control": "public, max-age=3600"},
        )

    # ---------- CARTA ----------
    @app.get("/", response_class=HTMLResponse)
    async def carta(mesa: int | None = None, rapido: int | None = None):
        # ?rapido=1 → el JS resuelve la mesa "Para llevar" por /api/mesas
        if mesa is None and not rapido:
            return HTMLResponse(content=_pagina_sin_mesa(get_settings()))
        html_file = STATIC_DIR / "carta.html"
        if not html_file.exists():
            raise HTTPException(500, "carta.html no encontrado")
        return HTMLResponse(
            content=html_file.read_text(encoding="utf-8"),
            headers=_NO_CACHE,
        )

    # ---------- API ----------
    @app.get("/api/config")
    async def api_config():
        return JSONResponse(
            content=get_settings().public_dict(), headers=_NO_CACHE,
        )

    @app.get("/api/menu")
    async def api_menu():
        settings = get_settings()
        try:
            with get_db_session() as s:
                productos = (
                    s.query(Producto)
                    .filter(Producto.disponible.is_(True))
                    .order_by(Producto.categoria, Producto.nombre)
                    .all()
                )
                menu: dict[str, list[dict]] = {}
                categorias: list[str] = []
                for prod in productos:
                    cat = prod.categoria or "General"
                    if cat not in menu:
                        menu[cat] = []
                        categorias.append(cat)
                    menu[cat].append(prod.to_dict(settings.moneda))
            return JSONResponse(
                content={"success": True, "menu": menu, "categorias": categorias},
                headers=_NO_CACHE,
            )
        except Exception:
            log.exception("Error obteniendo menú")
            return JSONResponse(
                status_code=500,
                content={"success": False, "mensaje": "Error al cargar el menú"},
            )

    @app.get("/api/mesas")
    async def api_mesas():
        """Lista de mesas activas. La web la usa para el modo 'Para llevar'."""
        with get_db_session() as s:
            mesas = (
                s.query(Mesa)
                .filter(Mesa.activa.is_(True))
                .order_by(Mesa.numero)
                .all()
            )
            return JSONResponse(
                content={
                    "success": True,
                    "mesas": [m.to_dict() for m in mesas],
                },
                headers=_NO_CACHE,
            )

    @app.post("/api/pedido/{mesa_id}")
    async def crear_pedido(mesa_id: int, data: NuevoPedido):
        try:
            with get_db_session() as s:
                mesa = s.get(Mesa, mesa_id)
                if mesa is None:
                    raise HTTPException(404, "Mesa no encontrada")
                if not mesa.activa:
                    raise HTTPException(400, "La mesa no está activa")

                productos: dict[int, Producto] = {}
                for item in data.items:
                    if item.producto_id in productos:
                        continue
                    prod = s.get(Producto, item.producto_id)
                    if prod is None or not prod.disponible:
                        raise HTTPException(
                            400, f"Producto #{item.producto_id} no disponible"
                        )
                    productos[item.producto_id] = prod

                pedido = Pedido(
                    mesa_id=mesa_id, estado="pendiente",
                    notas=data.notas.strip() or None,
                )
                s.add(pedido)
                s.flush()
                for item in data.items:
                    prod = productos[item.producto_id]
                    s.add(DetallePedido(
                        pedido_id=pedido.id, producto_id=prod.id,
                        cantidad=item.cantidad, precio_unitario=prod.precio,
                    ))
                s.flush()
                pedido.calcular_total()
                pid, ptotal, mesa_nombre = pedido.id, pedido.total, mesa.nombre

            log.info("Nuevo pedido #%s para %s (total %.2f)", pid, mesa_nombre, ptotal)
            return {"success": True, "pedido_id": pid, "total": ptotal}

        except HTTPException:
            raise
        except Exception:
            log.exception("Error creando pedido")
            return JSONResponse(
                status_code=500,
                content={"success": False, "mensaje": "Error interno al crear el pedido"},
            )

    @app.get("/api/pedido/{pedido_id}")
    async def estado_pedido(pedido_id: int):
        settings = get_settings()
        with get_db_session() as s:
            pedido = s.get(Pedido, pedido_id)
            if pedido is None:
                raise HTTPException(404, "Pedido no encontrado")
            return JSONResponse(
                content={
                    "id": pedido.id, "estado": pedido.estado,
                    "total": pedido.total,
                    "tiempo_estimado": settings.tiempo_estimado,
                },
                headers=_NO_CACHE,
            )

    @app.get("/api/health")
    async def health():
        return {"status": "ok", "local": get_settings().nombre_local}

    return app


def _pagina_sin_mesa(settings: Settings) -> str:
    nombre = html.escape(settings.nombre_local)
    eslogan = html.escape(
        settings.eslogan or "Escanea el código QR de tu mesa para ver la carta."
    )
    color = html.escape(settings.color_primario)
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{nombre}</title>
<style>
body{{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;
background:#0a0a0d;color:#ebe6e0;font-family:Georgia,'Times New Roman',serif;
text-align:center;padding:2rem}}
h1{{color:{color};font-weight:500;letter-spacing:.02em}}
p{{color:#8a8892;max-width:420px;line-height:1.7;margin:.5rem 0;font-family:system-ui,sans-serif}}
</style></head><body><div>
<h1>{nombre}</h1>
<p>{eslogan}</p>
<p><em>Esta carta requiere un enlace con número de mesa.</em></p>
</div></body></html>"""


def crear_servidor(settings: Settings) -> "uvicorn.Server":
    import uvicorn

    app = create_app(lambda: settings)
    config = uvicorn.Config(
        app, host="0.0.0.0", port=settings.puerto,
        log_level="warning", access_log=False,
    )
    server = uvicorn.Server(config)
    log.info(
        "Servidor configurado en http://%s:%s",
        detect_local_ip(), settings.puerto,
    )
    return server
