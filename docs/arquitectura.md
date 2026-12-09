# Arquitectura de BomApettite v3

## Principios

1. **Separación estricta** `core/` (lógica, sin Qt) / `ui/` (PySide6) / `server/` (FastAPI).
2. **Configuración como código**: `Settings` es un dataclass con saneamiento en
   `__post_init__`. Valores inválidos se autocorrigen al cargar.
3. **Persistencia atómica**: `write_json` escribe a `.tmp` y hace `replace`.
   Si el proceso muere a mitad, el archivo original sobrevive.
4. **Sesiones con context manager**: `get_db_session()` hace commit al salir sin
   excepción, rollback si hay error, cierra siempre.
   `expire_on_commit=False` evita `DetachedInstanceError` en atributos ya cargados.
5. **Eager loading explícito** donde la UI necesita relaciones fuera de la
   sesión (`pedidos_activos`, `pedidos_periodo`). `expire_on_commit=False` **no**
   cubre lazy-load de relaciones nunca cargadas.
6. **Servidor desacoplado del hilo**: `crear_servidor(settings)` devuelve un
   `uvicorn.Server` configurado; el llamador lo corre en un `QThread` y lo para
   con `should_exit = True` (nunca `terminate()`).
7. **Config en caliente**: `create_app(get_settings)` recibe un **callable**.
   La UI muta `self.settings` **en sitio**, el servidor ve los cambios sin reiniciar.
8. **Degradación elegante**: sonidos y notificaciones caen a beep / log si el
   backend no está disponible. La impresora cae a `.txt` si no hay hardware.

## Diagrama

```mermaid
flowchart LR
    subgraph Clientes["Clientes en WiFi local"]
        Browser["carta.html<br/>carta.css<br/>carta.js<br/>?mesa=N o ?rapido=1"]
    end

    subgraph PC["PC del restaurante"]
        subgraph UI["bomapettite/ui/ (PySide6)"]
            MW["main_window.py<br/>ServidorThread"]
            Tabs["tabs/<br/>pedidos · mesas · menú<br/>dashboard · reportes · config"]
            Dlg["dialogs/<br/>producto · mesa · qr_viewer<br/>pago · impresora"]
        end
        subgraph Core["bomapettite/core/"]
            DB["db.py · models.py"]
            Svc["qr · tickets · reports<br/>sounds · notify · escpos"]
        end
        subgraph Srv["bomapettite/server/"]
            App["app.py (FastAPI)<br/>crear_servidor()"]
            Static["static/ (carta móvil)"]
        end
        Disk[("~/.config/bomapettite/<br/>bomapettite.db<br/>config.json<br/>assets/ · logs/")]
    end

    Browser -- "HTTP · /?mesa=N<br/>/api/config, /api/menu<br/>POST /api/pedido/{mesa}" --> App
    App --> DB --> Disk
    Tabs -- "señales Qt +<br/>sesiones SQLAlchemy" --> DB
    Svc --> Disk
    MW -- "QThread + should_exit" --> App
    App -. "polling 5s<br/>GET /api/pedido/{id}" .-> Browser
```

## Componentes

| Módulo | Responsabilidad |
|--------|-----------------|
| `bomapettite/config.py` | Rutas por SO, `Settings` validado, `detect_local_ip()` |
| `bomapettite/app.py` | Arranque: logging, tema, `MainWindow` |
| `core/db.py` | Engine SQLite, `get_db_session`, `init_db` (crea "Para llevar") |
| `core/models.py` | `Mesa`, `Producto`, `Pedido`, `DetallePedido` |
| `core/qr.py` | QR con leyenda (nombre + URL) por mesa |
| `core/tickets.py` | Tickets de 42 columnas (cocina / cliente / pago) |
| `core/reports.py` | Resumen, top productos, ventas por hora/categoría, KPIs, exportación |
| `core/escpos.py` | Impresión ESC/POS (red/USB) con fallback `lp` (CUPS) y Windows |
| `core/sounds.py` | `QSoundEffect` con preload, fallback a beep |
| `core/notify.py` | Notificaciones vía bandeja del sistema, fallback a log |
| `server/app.py` | App factory FastAPI + `crear_servidor()` |
| `server/static/` | Carta móvil (HTML+CSS+JS vanilla) |
| `ui/theme.py` | Fusion + paleta oscura + QSS dinámico con `font_size` |
| `ui/icons.py` | Iconos QtAwesome con alias semánticos |
| `ui/main_window.py` | Cabecera, pestañas, statusbar, bandeja, `ServidorThread` |
| `ui/tabs/*` | Pedidos, mesas, menú, dashboard, reportes, configuración |
| `ui/dialogs/*` | Producto, mesa, pago, visor QR, configuración de impresora |

## Flujo de un pedido

1. Cliente escanea QR → abre `http://IP:8000/?mesa=N` (o `?rapido=1`).
2. `carta.js` consulta `/api/config` y `/api/menu` (ambos con `Cache-Control: no-store`).
3. Cliente arma el carrito y confirma → `POST /api/pedido/{mesa_id}` con
   `{items: [{producto_id, cantidad}], notas}`.
4. **Validación previa**: si algún producto no está disponible o la mesa está
   inactiva, se lanza `HTTPException(400)` **antes** de crear el `Pedido`.
   No se commitea pedido parcial.
5. `PedidosTab` (polling cada 3 s) detecta el nuevo ID y emite `nuevo_pedido`.
6. `MainWindow._on_nuevo_pedido` reproduce el sonido y muestra notificación.
7. Personal avanza el estado: `pendiente → preparando → listo → entregado`.
8. Cliente ve el estado en el banner (polling cada 5 s).
9. Personal cobra con `PagoDialog` (calcula cambio, genera ticket).

## Escritura vs lectura

- **Cliente** sólo escribe por `POST /api/pedido`.
- **Desktop** lee del mismo SQLite y muta el estado vía `get_db_session()`.
- **Una sola fuente de verdad**, sin sockets ni colas. Polling cada 3 s
  (desktop) y 5 s (cliente) es más que suficiente para un restaurante.

## Decisiones respecto a v1 y v2

| Aspecto | v1 | v2 | v3 |
|---|---|---|---|
| App FastAPI | global + flag `_cors_configured` | app factory | **`create_app(get_settings)`** |
| CORS | dinámico (roto) | `*` fijo | **`*` + `no-store`** |
| Ajustes | `config/local.json` | `Settings` dataclass | **`Settings` + mutación en sitio** |
| Estilo desktop | QSS coral | Arch azul | **Arch azul (#1793d1) + QtAwesome** |
| QR | sin leyenda | sin leyenda | **con nombre + URL** |
| Carta móvil | rica (XSS) | limpia (sin escape) | **rica + XSS-safe** |
| Buscador | sí | no | **sí** |
| Polling cliente | no | sí | **sí + banner animado** |
| Dashboard | `estadisticas.py` | `ReportesTab` (mínimo) | **Qt Charts + KPIs** |
| Impresión | texto plano | texto plano | **ESC/POS + fallback CUPS** |
| Listas de tarjetas | grid comprimible | grid comprimible | **vertical scrollable sin compresión** |
| Tamaño de fuente | fijo | fijo | **configurable (10-20 px)** |
| Tests | pytest básico | "pendientes" | **pytest + CI (Linux+Win × py3.10-3.12)** |

## Hoja de ruta

Completado en v3.0:

- Búsqueda + filtros por categoría en la carta
- Modo "pedido rápido" (`?rapido=1` + mesa virtual `numero=0`)
- Dashboard con gráficos Qt Charts
- Impresión térmica ESC/POS + CUPS
- Iconos QtAwesome en toda la UI
- Font size configurable
- Listas scrollables (mesas y menú)

Pendiente futuro:

- **v3.1** — Multi-idioma (es/en) en carta y desktop
- **v3.2** — Notas por item individual en el carrito
- **v3.3** — Service worker en la carta móvil (carga offline instantánea)
- **v4.0** — Sincronización opcional con servidor central (backup en la nube)

## Extensiones

- Migrar SQLite a PostgreSQL cambiando una línea en `core/db.py`.
- Enchufar SSE o WebSocket en vez de polling sin tocar la UI.
- Envolver `create_app` en un `Dockerfile` para modo "solo servidor" en NAS/RPi.
