# Seguridad y limitaciones

BomApettite es un sistema para **red local de un restaurante**. Su modelo
de amenaza es acotado y asume confianza entre los dispositivos de esa red.
Este documento explicita el posture actual y las decisiones de diseño.

## Lo que NO tiene

### Sin autenticación

Los endpoints `/api/*` son **públicos** dentro de la red local. Cualquiera
conectado a la misma WiFi puede:

- Ver `/api/config` y `/api/menu`.
- `POST /api/pedido/{mesa_id}` creando pedidos (útil para demostración pero
  también para spam).
- `GET /api/pedido/{id}` leyendo el estado de cualquier pedido.

**No hay login, token, ni API key.** Decisión consciente: el caso de uso es un
restaurante donde los clientes están físicamente presentes y usan el QR de su
mesa. Añadir autenticación rompería la UX (habría que repartir credenciales
por mesa) sin ganancia real de seguridad.

**Si tu red es compartida** (coworking, hotel, WiFi abierta), el sistema
debería vivir en su propia VLAN o SSID aislado.

### CORS `allow_origins=["*"]`

Necesario para que los móviles puedan consumir la API desde cualquier IP
de la red local. No usa cookies (`allow_credentials=False`), así que no hay
riesgo de CSRF real.

### HTTP en claro (sin TLS)

Todo el tráfico va por HTTP sin encriptar. En una WiFi con contraseña
WPA2/WPA3, el tráfico entre el móvil y el PC está protegido a nivel de enlace.
En una WiFi **abierta**, un atacante puede ver los pedidos y los totales.

**Si vendes a un local con WiFi abierta al público**, considera:

- Poner el SSID del personal con contraseña y el de clientes en una VLAN
  separada que solo permita tráfico al puerto 8000 del servidor.
- O usar un túnel (Cloudflare Tunnel, Tailscale) con HTTPS.
- O añadir un `nginx` delante con `listen 443 ssl` y un certificado
  autofirmado + instructivo para aceptar la excepción.

### Una instancia por local

No es multi-tenant. Cada restaurante corre su propia instancia con su
propia SQLite. No hay concepto de "empresa" ni "sucursales". Cada
instalación es independiente y sus datos viven en el PC del local.

### SQLite y concurrencia

Un escritor a la vez. Con `NullPool` y `check_same_thread=False`, es
suficiente para 1 cajero + 10-20 mesas simultáneas. Para >30 mesas
concurrentes, considera PostgreSQL (cambiar `create_engine` en `core/db.py`).

## Lo que SÍ tiene

### Validación de entrada

- **Pydantic** valida el schema del `POST /api/pedido`: `items` es una lista
  con `min_length=1`, `cantidad` en `[1, 99]`, `producto_id` debe ser int.
- **`HTTPException`** se re-lanza antes de cualquier `except Exception` para
  que FastAPI arme la respuesta correcta.
- **No se commitean pedidos parciales**: la validación de todos los productos
  ocurre antes de crear el `Pedido`.

### Escape XSS

Todo dato dinámico de la carta pasa por `esc()`, `escAttr()` o `safeUrl()`
antes de interpolarse en HTML. Un producto con `<script>alert(1)</script>`
en el nombre **no ejecuta código**; se muestra escapado.

`socialUrl()` valida que los campos de Facebook/Instagram/etc. empiecen por
`https://` (o sean un username válido). Un `javascript:alert(1)` en el campo
`facebook` **no se convierte en enlace**.

### Path traversal mitigado

`guardar_ticket()` sanitiza el nombre del archivo con
`"".join(c for c in nombre if c.isalnum() or c in "-_.")`. Un intento de
`nombre="../../etc/passwd"` se convierte en `etcpasswd`.

### Sin ejecución de código remoto

- No se usa `eval()`, `exec()`, `pickle` ni `yaml.load` sobre input externo.
- Las imágenes de producto se sirven como estáticos; no se procesan.
- Los tickets son texto plano; no se interpretan.

## Recomendaciones de despliegue

### Escenario típico (restaurante con WiFi privada)

✅ **Recomendado.** WPA2/WPA3 con contraseña, red separada para invitados.
Firewall del PC bloquea todo excepto el puerto 8000 desde la red local.

### Escenario público (WiFi abierta)

⚠️ **No recomendado** sin VLANs o TLS. Si es inevitable:

- Crea un SSID "BomApettite" con contraseña solo para clientes.
- Aísla ese SSID del resto.
- Considera `iptables` para limitar el puerto 8000 al SSID del personal.

### Escenario multi-local

❌ **Fuera de scope v3.** Cada local corre su instancia. Un servidor central
está en el roadmap v4.0.

## Reporte de vulnerabilidades

Si encuentras un problema de seguridad, **no lo publiques en un issue abierto**.
Escribe a Dragoland por Telegram [@Dragoland_OP](https://t.me/Dragoland_OP)
o por email (ver el perfil de GitHub). Se reconocerá públicamente el reporte
en el CHANGELOG cuando se publique el parche.
