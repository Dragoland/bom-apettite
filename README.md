<p align="center">
  <img src="./bomapettite/assets/Logo.png" alt="BomApettite" width="140" />
</p>

# 🍽️ BomApettite v3.0

Sistema de gestión de pedidos para restaurantes y cafeterías mediante
**códigos QR**. Los clientes ordenan desde su móvil escaneando el QR de la
mesa; cocina y caja administran desde un panel de escritorio. Funciona
**100% offline** en la red local WiFi del establecimiento.

Proyecto de fusión v1+v2: la UX de la v1 (búsqueda, drawer, skeleton) con la
arquitectura de la v2 (`core/` sin Qt, `Settings` sanitizado, app factory).

---

## Características

### Carta digital (móvil)
- Menú por categorías con imágenes, descripciones y precio.
- Búsqueda instantánea y filtros por categoría.
- Carrito con drawer completo, cantidades y notas para cocina.
- **Seguimiento del pedido en vivo** cada 5 s: *pendiente → preparando → listo → entregado*.
- Modo **"Para llevar"** (`?rapido=1`) sin mesa física.
- Escape XSS en todos los campos dinámicos.
- Paleta elegante configurable (oro, cobre, terracota, burdeos, verde bosque, azul noche…).
- Respeto de `prefers-reduced-motion` y `safe-area-inset` en iOS.

### Panel de escritorio (PySide6)
- **Monitor de pedidos** en tiempo real con notificaciones sonoras y bandeja del sistema.
- **Dashboard** con KPIs (ingresos, pedidos, ticket promedio, producto estrella)
  y gráficos Qt Charts: ventas por hora y por categoría.
- **Gestión de mesas** con QR único por mesa (con leyenda) y regeneración automática al renombrar.
- **Editor de menú** con imágenes, búsqueda, activar/desactivar y validación de duplicados.
- **Reportes** con exportación Excel (multi-hoja), CSV y JSON.
- **Impresión térmica ESC/POS** con `python-escpos` (red, USB) o CUPS (`lp`).
  Auto-impresión configurable al llegar un pedido o al marcarlo como entregado.
- **Configuración completa**: identidad, redes sociales, doble teléfono, logo,
  moneda, impuesto, propinas, colores, puerto, impresora.

### Backend
- **FastAPI + Uvicorn** embebido en un hilo Qt con apagado graceful.
- **SQLAlchemy 2.0** con `expire_on_commit=False` y eager loading donde se necesita.
- **SQLite** embebida (cero configuración, un solo punto de venta).
- **CORS abierto** (`*`) por diseño — red local sin autenticación.
- **`Cache-Control: no-store`** en `/api/config` y `/api/menu` para que la
  configuración nueva se refleje al instante.
- **Mesa virtual "Para llevar"** (`numero=0`) creada idempotentemente en el arranque.

---

## Stack

| Capa | Tecnología |
|------|-----------|
| Backend | Python 3.10+, FastAPI, Uvicorn |
| ORM | SQLAlchemy 2.0, SQLite |
| Desktop | PySide6 (Qt 6) |
| Carta móvil | HTML5, CSS3, JavaScript vanilla |
| QR | `qrcode` + Pillow |
| Reportes | `openpyxl` (Excel), CSV/JSON nativos |
| Impresión | `python-escpos` + fallback CUPS |

---

## Instalación

Requiere Python 3.10 o superior.

```bash
git clone https://github.com/Dragoland/bom-apettite.git
cd bom-apettite

python -m venv .venv
source .venv/bin/activate     # Linux/macOS
# .venv\Scripts\activate      # Windows

pip install -e .
python main.py
```

**Linux extra:** PySide6 necesita `libegl1`, `libxcb-cursor0` y otros.
En Ubuntu/Debian:

```bash
sudo apt install libegl1 libgl1 libxkbcommon-x11-0 \
                 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 \
                 libxcb-randr0 libxcb-render-util0 libxcb-shape0 \
                 libxcb-xinerama0 libxcb-xkb1
```

---

## Uso rápido

1. Arranca la app. El servidor se inicia solo en el puerto configurado (8000 por defecto).
2. En **Configuración** define nombre, logo, moneda, colores, teléfonos y redes.
3. En **Mesas y QR** crea las mesas. Cada una genera un PNG con su QR.
   Imprímelo y pégalo en la mesa.
4. En **Menú** carga tus productos con imagen y categoría.
5. Los clientes escanean, piden, y tú los ves en **Pedidos**.
6. Cobra con el diálogo de efectivo (teclado numérico y cálculo de cambio).
7. Exporta reportes de **Dashboard** o **Reportes**.

**Modo "Para llevar":** en Mesas y QR pulsa **"QR Para llevar"** para obtener
el QR que abre la carta sin mesa física. Los pedidos llegan como `#N · Para llevar`.

---

## Datos del usuario

| SO | Carpeta |
|----|---------|
| Linux | `~/.config/bomapettite/` |
| Windows | `%APPDATA%\BomApettite\` |
| macOS | `~/Library/Application Support/BomApettite/` |

Contiene:

```
bomapettite.db      ← base de datos SQLite
config.json         ← ajustes del local
assets/
  logo.png          ← logo copiado
  product_images/   ← imágenes de productos
  qr_codes/         ← PNGs de QR por mesa
  sounds/           ← new_order.wav, pedido_listo.wav (opcional)
  icon.png          ← icono de la bandeja (opcional)
  tickets/          ← tickets .txt persistentes
exports/            ← reportes generados
logs/               ← app.log
```

**Backup:** copia la carpeta completa. **Restaurar:** reemplázala con la app cerrada.
Ver [docs/backup.md](docs/backup.md).

---

## API

La carta móvil consume:

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/` | Página "escanea el QR" (sin mesa) o carta (con `?mesa=N` o `?rapido=1`) |
| `GET` | `/api/config` | Configuración pública del local |
| `GET` | `/api/menu` | Menú por categorías |
| `GET` | `/api/mesas` | Lista de mesas activas |
| `POST` | `/api/pedido/{mesa_id}` | Crear pedido |
| `GET` | `/api/pedido/{pedido_id}` | Estado del pedido (polling) |
| `GET` | `/api/health` | Health check |

Detalle y ejemplos con `curl` en [docs/API.md](docs/API.md).

---

## Desarrollo

```bash
pip install -e ".[dev]"
pip install httpx            # TestClient lo requiere

pytest                       # tests
ruff check .                 # lint
ruff format .                # formatear
```

O con Make:

```bash
make dev && make test && make lint
```

CI corre en GitHub Actions sobre Linux y Windows con Python 3.10, 3.11 y 3.12.

---

## Documentación adicional

- [docs/arquitectura.md](docs/arquitectura.md) — diagrama, decisiones, roadmap
- [docs/troubleshooting.md](docs/troubleshooting.md) — 8 problemas comunes y sus fixes
- [docs/security.md](docs/security.md) — postura de seguridad (sin auth por diseño)
- [docs/API.md](docs/API.md) — endpoints con ejemplos
- [docs/backup.md](docs/backup.md) — respaldo y restauración
- [docs/manual.md](docs/manual.md) — manual de uso
- [CHANGELOG.md](CHANGELOG.md) — historial de versiones

---

## Autor

**Dragoland**
Estudiante de Ingeniería en Ciencias Informáticas · UCI — La Habana, Cuba
GitHub: [@Dragoland](https://github.com/Dragoland) · Telegram: [@Dragoland_OP](https://t.me/Dragoland_OP)

---

## Licencia

MIT © 2026 Dragoland. Ver [LICENSE](LICENSE).

La **versión preparada** (ejecutable/instalador firmado, assets preconfigurados,
soporte técnico básico y actualizaciones por un año) se distribuye por
**100 USD** en [bitcriollo.pages.dev](https://bitcriollo.pages.dev). El
código fuente es y seguirá siendo libre.

## Capturas de pantalla

<p align="center"> 
  <img src="./screenshots/screenshot-1.png" alt="Captura 1" width="48%" /> 
  <img src="./screenshots/screenshot-2.png" alt="Captura 2" width="48%" /> 
</p> 
<p align="center"> 
  <img src="./screenshots/screenshot-3.png" alt="Captura 3" width="48%" /> 
  <img src="./screenshots/screenshot-4.png" alt="Captura 4" width="48%" /> 
</p> 
