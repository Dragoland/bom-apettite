# API de BomApettite

Base URL: `http://{IP}:{PUERTO}` (por defecto `http://192.168.x.x:8000`).

Todos los endpoints devuelven JSON salvo `/`, `/static/*`, `/images/*` y `/logo`.

Los endpoints `/api/config` y `/api/menu` envían `Cache-Control: no-store`
para que la configuración nueva se refleje al instante.

## GET `/`

- Sin query → página "escanea el QR" (HTML).
- `?mesa=N` → carta móvil.
- `?rapido=1` → carta móvil en modo "Para llevar" (el JS resuelve la mesa virtual).

## GET `/api/config`

Configuración pública del local.

```bash
curl http://192.168.1.10:8000/api/config
```

```json
{
  "nombre_local": "La Casa de la Abuela",
  "eslogan": "Comida casera desde 1985",
  "direccion": "Calle 23 #456, Vedado",
  "telefono_fijo": "5371234567",
  "telefono_movil": "+5351234567",
  "email": "hola@abuela.cu",
  "facebook": "https://facebook.com/lacasadelabuela",
  "instagram": "https://instagram.com/lacasadelabuela",
  "youtube": "",
  "twitter": "",
  "moneda": "$",
  "impuesto": 0.0,
  "propina_sugerida": "10%",
  "tiempo_estimado": 20,
  "color_primario": "#1793d1",
  "mensaje_bienvenida": "¡Bienvenido! Escanea el menú y ordena desde tu móvil.",
  "logo_url": "/logo"
}
```

> `color_primario` es el acento de la **carta móvil**. Por defecto es Arch Azul
> (`#1793d1`), pero el dueño puede cambiarlo desde **Configuración → Color del local**
> (Oro Cálido, Cobre, Terracota, Burdeos, Verde Bosque, Azul Noche, Coral, Morado).
> El tema del desktop **siempre** es Arch Azul, independientemente de este valor.

## GET `/api/menu`

Menú por categorías, solo productos disponibles.

```bash
curl http://192.168.1.10:8000/api/menu
```

```json
{
  "success": true,
  "categorias": ["Bebidas", "Principales"],
  "menu": {
    "Principales": [
      {
        "id": 1,
        "nombre": "Ropa vieja",
        "descripcion": "Con arroz y plátano",
        "precio": 12.5,
        "categoria": "Principales",
        "imagen": "/images/prod_ropa_vieja_20250101.png",
        "disponible": true,
        "moneda": "$"
      }
    ],
    "Bebidas": []
  }
}
```

## GET `/api/mesas`

Lista de mesas activas. Incluye la mesa virtual "Para llevar" (`numero: 0`).

```bash
curl http://192.168.1.10:8000/api/mesas
```

```json
{
  "success": true,
  "mesas": [
    {"id": 1, "numero": 0, "nombre": "Para llevar", "activa": true},
    {"id": 2, "numero": 1, "nombre": "Ventana", "activa": true},
    {"id": 3, "numero": 2, "nombre": "Terraza", "activa": true}
  ]
}
```

## POST `/api/pedido/{mesa_id}`

Crea un pedido. Requiere `Content-Type: application/json`.

**Validaciones:**

- `items`: array de al menos 1 elemento.
- `cantidad`: entero entre 1 y 99.
- Todos los productos deben existir y estar disponibles.
- La mesa debe existir y estar activa.

Si **cualquier** validación falla, se lanza 400 **antes** de crear el pedido
(no se commitea pedido parcial).

```bash
curl -X POST http://192.168.1.10:8000/api/pedido/2 \
  -H "Content-Type: application/json" \
  -d '{
    "items": [
      {"producto_id": 1, "cantidad": 2},
      {"producto_id": 5, "cantidad": 1}
    ],
    "notas": "sin cebolla"
  }'
```

```json
{"success": true, "pedido_id": 42, "total": 30.0}
```

**Errores:**

| Código | Motivo |
|--------|--------|
| 400 | Mesa inactiva / producto no disponible / producto inexistente |
| 404 | Mesa no encontrada |
| 422 | Schema inválido (cantidad 0, `items` vacío…) |
| 500 | Error interno (raro) |

## GET `/api/pedido/{pedido_id}`

Estado actual del pedido. Diseñado para polling del cliente.

```bash
curl http://192.168.1.10:8000/api/pedido/42
```

```json
{
  "id": 42,
  "estado": "preparando",
  "total": 30.0,
  "tiempo_estimado": 20
}
```

`estado`: `pendiente` | `preparando` | `listo` | `entregado` | `cancelado`.

## GET `/api/health`

Health check. Útil para smoke tests.

```bash
curl http://192.168.1.10:8000/api/health
```

```json
{"status": "ok", "local": "La Casa de la Abuela"}
```

## GET `/logo`

Devuelve el logo configurado (imagen). Cacheado 1 hora. 404 si no hay.

## GET `/images/{filename}`

Sirve las imágenes de producto. Cacheado por defecto.

## GET `/static/*`

Assets de la carta móvil (`css/carta.css`, `js/carta.js`, `carta.html`).

## Flujo típico de integración

```bash
# 1. Verificar que el servidor responde
curl http://IP:8000/api/health

# 2. Obtener config y menú
curl http://IP:8000/api/config
curl http://IP:8000/api/menu

# 3. Enviar pedido
PEDIDO=$(curl -sX POST http://IP:8000/api/pedido/2 \
  -H "Content-Type: application/json" \
  -d '{"items":[{"producto_id":1,"cantidad":1}]}')
echo "$PEDIDO"
# {"success":true,"pedido_id":42,"total":12.5}

# 4. Polling del estado
curl http://IP:8000/api/pedido/42
```

## Notas para integradores

- No hay autenticación: no envíes cookies ni tokens, no se usan.
- No hay websockets ni SSE: usar polling cada 3-5 s.
- La API está pensada para la **misma red local**. No expongas el puerto
  8000 a internet sin TLS y autenticación (ver `docs/security.md`).
