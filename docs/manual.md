# 📖 Manual de uso de BomApettite

Guía completa para instalar, configurar y operar BomApettite en un
restaurante, cafetería, bar o food truck.

**Versión del documento**: 1.0 · **Producto**: BomApettite 3.0
**Público**: dueño/a, gerente, cajero/a, mesero/a.
**Duración de lectura**: ~25 minutos. Puesta en marcha real: ~20 minutos.

---

## Índice

1. [Qué es BomApettite](#1-qué-es-bomapettite)
2. [Instalación](#2-instalación)
3. [Primer arranque](#3-primer-arranque)
4. [Configurar el local](#4-configurar-el-local)
5. [Preparar las mesas (QR)](#5-preparar-las-mesas-qr)
6. [Cargar el menú](#6-cargar-el-menú)
7. [El día a día: monitorear pedidos](#7-el-día-a-día-monitorear-pedidos)
8. [Cobrar y cerrar mesas](#8-cobrar-y-cerrar-mesas)
9. [Impresora térmica](#9-impresora-térmica)
10. [Dashboard y reportes](#10-dashboard-y-reportes)
11. [Modo "Para llevar"](#11-modo-para-llevar)
12. [Qué ve el cliente en su móvil](#12-qué-ve-el-cliente-en-su-móvil)
13. [Respaldos](#13-respaldos)
14. [Apagar y cerrar el día](#14-apagar-y-cerrar-el-día)
15. [Preguntas frecuentes](#15-preguntas-frecuentes)
16. [Atajos de teclado](#16-atajos-de-teclado)
17. [Glosario](#17-glosario)

---

## 1. Qué es BomApettite

BomApettite es un **sistema de pedidos por QR** para restaurantes. El cliente
escanea el código QR de su mesa, ve el menú en su propio móvil, pide, y el
pedido aparece en la pantalla del local (tu PC). Al final, tú cobras y cierras.

**Lo que necesitas para que funcione**:

- Un PC de escritorio o portátil (Windows, Linux o Mac).
- Un router WiFi en el local (el mismo de siempre).
- Los móviles de los clientes (los suyos).
- Opcional: una impresora térmica para tickets.

**Lo que NO necesitas**:

- Internet.
- Una cuenta en la nube.
- Una tablet específica.
- Que los clientes instalen una app.

Todo funciona **100% dentro de tu red local**.

---

## 2. Instalación

### 2.1 Requisitos

- **Python 3.10 o superior** instalado en el PC.
- **~200 MB** de disco libre.
- **Windows 10+, Ubuntu 22.04+ o macOS 12+**.

Para verificar que tienes Python, abre una terminal:

```bash
python --version
```

Debe responder `Python 3.10.x` o superior. Si no lo tienes, descárgalo de
[python.org](https://www.python.org/downloads/) y, **en Windows**, marca la
casilla **"Add Python to PATH"** durante la instalación.

### 2.2 Instalación paso a paso

1. Descarga el proyecto:

   ```bash
   git clone https://github.com/Dragoland/bom-apettite.git
   cd bom-apettite
   ```

   Si no tienes `git`, descarga el ZIP desde el botón verde **"Code → Download ZIP"**
   en GitHub, descomprímelo y abre una terminal dentro de esa carpeta.

2. Instala el programa:

   ```bash
   pip install -e .
   ```

   En algunos sistemas necesitas `pip3` en lugar de `pip`.

3. Verifica que se instaló:

   ```bash
   python -c "import bomapettite; print(bomapettite.__version__)"
   ```

   Debe responder `3.0.0`.

### 2.3 Problemas en Linux

PySide6 necesita algunas librerías del sistema. En Ubuntu/Debian:

```bash
sudo apt install libegl1 libgl1 libxkbcommon-x11-0 \
                 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 \
                 libxcb-randr0 libxcb-render-util0 libxcb-shape0 \
                 libxcb-xinerama0 libxcb-xkb1
```

Si al arrancar ves un error de `libEGL.so.1`, este comando lo resuelve.

---

## 3. Primer arranque

1. Abre una terminal en la carpeta del proyecto.
2. Ejecuta:

   ```bash
   python main.py
   ```

3. Aparece la ventana principal con el botón **"INICIAR SERVIDOR"**.

**El servidor arranca solo** a los 2-3 segundos. En la esquina superior verás:

> ● Servidor activo

Y en la barra inferior:

> Servidor: ● http://192.168.1.X:8000

Anota esa dirección **192.168.1.X**. Es la que usará tu red local para llegar
a la carta. La X cambia según tu router.

### 3.1 Primera vez

En la primera ejecución, BomApettite crea automáticamente:

- La base de datos con la mesa **"Para llevar"**.
- La carpeta de datos del usuario (ver [sección 13](#13-respaldos)).
- Las carpetas `assets/`, `tickets/`, `qr_codes/` dentro de esa carpeta.

No tienes que hacer nada. Solo abre **Configuración** (siguiente sección).

---

## 4. Configurar el local

Ve a la pestaña **⚙️ Configuración**.

### 4.1 Identidad

Rellena los campos:

| Campo | Qué poner | Ejemplo |
|-------|-----------|---------|
| Nombre | Nombre comercial | La Casa de la Abuela |
| Eslogan | Lema corto (opcional) | Comida casera desde 1985 |
| Dirección | Dirección física | Calle 23 #456, Vedado |
| Teléfono fijo | Teléfono del local | 53 7 123 4567 |
| Teléfono móvil | WhatsApp / celular | +53 5 123 4567 |
| Email | Correo de contacto | hola@abuela.cu |
| Mensaje de bienvenida | Frase que verá el cliente | ¡Bienvenido! Pide desde tu móvil. |

**Todos los campos son opcionales excepto el nombre**. Lo que dejes en blanco
no aparecerá en la carta ni en los tickets.

### 4.2 Logo

1. Pulsa **"Elegir…"** al lado del recuadro del logo.
2. Selecciona un archivo `.png`, `.jpg` o `.webp` (idealmente cuadrado, 300×300
   o más).
3. Verás una **vista previa** en el recuadro.

> 💡 **Truco**: un logo con fondo transparente (PNG) se ve mejor. Si tienes
> fondo blanco, recórtalo o pídele a tu diseñador una versión con fondo
> transparente.

### 4.3 Redes sociales

Los cuatro campos (Facebook, Instagram, YouTube, Twitter/X) aceptan **dos
formatos**:

- **URL completa**: `https://facebook.com/lacasadelabuela`
- **Solo el usuario**: `lacasadelabuela` o `@lacasadelabuela`

BomApettite completa el resto. Si dejas un campo vacío, esa red **no aparece**
en el footer de la carta.

### 4.4 Operación

| Campo | Qué significa |
|-------|---------------|
| Moneda | Símbolo mostrado en la carta y tickets. `$`, `€` o `CUP`. |
| Impuesto % | Solo informativo. No se suma al total. Si lo dejas en 0, no aparece. |
| Propina sugerida | Texto que aparece en el ticket del cliente (ej: `10%`). |
| Tiempo estimado | Minutos estimados de preparación. Se muestra al cliente en el estado del pedido. |
| Color del local | Acento visual de la carta (botones, precios, títulos). |
| Puerto del servidor | `8000` por defecto. Solo cámbialo si está ocupado. |

**Colores disponibles**:

- **Elegantes**: Oro Cálido, Cobre, Terracota, Burdeos, Verde Bosque, Azul Noche.
- **Clásicos**: Arch Azul, Coral, Morado.

> 💡 **Truco**: para restaurantes de alta cocina o cafeterías boutique, usa
> **Oro Cálido** o **Cobre** con tipografía serif (es la que ya viene).
> Para cadenas o comida rápida, **Arch Azul** o **Coral** con sans-serif.

### 4.5 Impresora

Lo veremos en detalle en la [sección 9](#9-impresora-térmica). Por ahora
déjalo en **"Sin impresora configurada"** si no tienes una.

### 4.6 Guardar

Pulsa **"Guardar configuración"**. Verás un mensaje en la barra inferior:

> Configuración guardada · refresca la web para ver los cambios

### 4.7 Verificar en la web

1. En el menú superior: **Servidor → Abrir carta en navegador**.
2. Se abre tu navegador con la URL de la carta. Verás un mensaje del tipo
   *"Esta carta requiere un enlace con número de mesa"* — es normal, aún no
   has creado mesas.

---

## 5. Preparar las mesas (QR)

Ve a la pestaña **🪑 Mesas y QR**.

### 5.1 Crear la primera mesa

1. Pulsa **"＋ Nueva mesa"**.
2. Rellena:
   - **Número**: `1` (o el que uses internamente).
   - **Nombre**: `Ventana`, `Terraza`, `VIP 1`, etc. Es el que verá el mesero
     en la app.
   - **Mesa activa**: déjalo marcado.
3. Pulsa **OK**.

Verás una tarjeta con:

- El nombre de la mesa.
- Un recuadro blanco con el **QR** ya generado (nombre + URL debajo).
- Botones **Ver QR**, **Editar**, **Eliminar**.

### 5.2 Imprimir el QR

1. Pulsa **"Ver QR"** en la tarjeta de la mesa.
2. Aparece una ventana con el QR grande.
3. Pulsa **"Abrir PNG"** → se abre el explorador de archivos con el archivo
   seleccionado.
4. Imprímelo desde ahí (o desde tu editor de imágenes).
5. Recórtalo y pégalo en la mesa.

> 💡 **Truco**: imprime los QR en tamaño **10×10 cm o mayor** para que el
> escaneo sea instantáneo incluso con poca luz. El QR está diseñado para verse
> bien en fondo oscuro o claro.

### 5.3 Renombrar una mesa

1. Pulsa **"Editar"** en la tarjeta.
2. Cambia el nombre.
3. Pulsa **OK**.

El QR se **regenera automáticamente** con el nuevo nombre.

### 5.4 Eliminar una mesa

1. Pulsa **"Eliminar"**.
2. Confirma.

> ⚠️ **Ojo**: no puedes eliminar una mesa que tenga **pedidos activos**
> (pendiente, preparando o listo). Termínalos primero.

### 5.5 Cuántas mesas crear

BomApettite no tiene límite. Crea las que necesites. Para una cafetería pequeña
con 8 mesas, tarda 2 minutos. Para un restaurante de 40 mesas, 10 minutos.

---

## 6. Cargar el menú

Ve a la pestaña **🍔 Menú**.

### 6.1 Crear la primera categoría

Las categorías se crean **al crear el primer producto**. No hay una pantalla
aparte. Cuando crees el primer producto, escribe la categoría (ej:
`Entrantes`) y se creará sola.

### 6.2 Crear un producto

1. Pulsa **"＋ Nuevo producto"**.
2. Rellena:

   | Campo | Ejemplo |
   |-------|---------|
   | Nombre | Croquetas de jamón |
   | Descripción | 6 unidades, receta de la casa |
   | Precio | 4.50 |
   | Categoría | Entrantes |
   | Imagen | (opcional, ver abajo) |
   | Disponible | (marcado por defecto) |

3. Pulsa **OK**.

El producto aparece en la tabla con su miniatura (si pusiste imagen).

### 6.3 Añadir imagen a un producto

1. Al crear o editar un producto, pulsa **"Elegir imagen…"**.
2. Selecciona un `.png`, `.jpg` o `.webp`.
3. Verás la **vista previa** en el recuadro.
4. Pulsa **OK** para guardar.

> 💡 **Truco**: usa imágenes cuadradas (400×400 px o más), con el plato
> centrado y fondo neutro. Se ven mucho mejor en la carta móvil. Si no tienes
> fotos profesionales, una foto con el móvil sobre una mesa de madera funciona
> perfectamente.

### 6.4 Editar, activar/desactivar, eliminar

Selecciona una fila de la tabla y pulsa el botón:

- **Editar**: cambia cualquier campo.
- **Activar/Desactivar**: si lo desactivas, **no aparece** en la carta del
  cliente pero se conserva el historial de pedidos. Útil cuando se acaba un
  plato.
- **Eliminar**: lo borra permanentemente. También borra su imagen.

### 6.5 Buscar

El campo de búsqueda de la parte superior busca en **nombre, descripción y
categoría**. Empieza a escribir y la tabla se filtra al instante.

### 6.6 Orden de las categorías

Las categorías aparecen en la carta **en orden alfabético**. Si quieres que
`Entrantes` salga antes que `Postres`, no hay forma de forzarlo — el sistema
ordena alfabéticamente. Para controlarlo, renómbralas con prefijos:
`1. Entrantes`, `2. Principales`, `3. Postres`.

---

## 7. El día a día: monitorear pedidos

La pestaña **📋 Pedidos** es el corazón operativo.

### 7.1 Lo que ves al abrir

Una cuadrícula con una **tarjeta por pedido activo**. Cada tarjeta muestra:

- Número del pedido (`#42`).
- Mesa (`Ventana`) o `Para llevar`.
- Hora.
- Estado coloreado: `PENDIENTE` (ámbar), `PREPARANDO` (azul),
  `LISTO` (verde).
- Lista de items con cantidades.
- Notas de la cocina (si las hay).
- Total.
- Botones de acción.

Arriba a la derecha: `N activos · actualizado HH:MM:SS`.

### 7.2 Cómo llega un pedido

Cuando un cliente envía un pedido:

1. La tarjeta **aparece sola** en pocos segundos (polling cada 3 s).
2. Suena una **campana** (si la configuraste).
3. Aparece una **notificación de escritorio**.
4. Si la impresora está configurada, se **imprime el ticket de cocina** automáticamente.

### 7.3 Avanzar el estado

Cada tarjeta tiene un botón **"→ Siguiente"** con la transición:

PENDIENTE → PREPARANDO → LISTO → ENTREGADO

Pulsa el botón cuando corresponda:

- **Pendiente → Preparando**: la cocina empieza a preparar.
- **Preparando → Listo**: el plato está listo para servir.
- **Listo → Entregado**: lo llevaste a la mesa.

El **cliente ve el cambio en su móvil** en pocos segundos.

### 7.4 Cancelar un pedido

Pulsa **"Cancelar"**. Confirma. El pedido desaparece de la lista y no cuenta
en las estadísticas.

### 7.5 Ver el ticket de cocina

Pulsa **"Ticket cocina"**. Se genera el `.txt` en
`~/.config/bomapettite/assets/tickets/` (o `%APPDATA%\BomApettite\assets\tickets\`
en Windows). Si tienes impresora, también se imprime.

### 7.6 Reimprimir

Puedes pulsar **"Ticket cocina"** varias veces. Cada vez genera un archivo
nuevo con timestamp, y lo imprime si hay impresora. Útil si el papel se rompió.

### 7.7 Qué hacer si un pedido no aparece

Si enviaste un pedido desde el móvil pero no aparece en 10 s:

1. Verifica que el servidor esté activo (`● Servidor activo` en el header).
2. Pulsa **"↻ Refrescar"** en la esquina superior derecha.
3. Verifica que la mesa siga activa en **Mesas y QR**.
4. Revisa el log: `~/.config/bomapettite/logs/app.log`.

---

## 8. Cobrar y cerrar mesas

### 8.1 Cobrar en efectivo

1. En la tarjeta del pedido, pulsa **"Cobrar"**.
2. Se abre el diálogo de pago:

   - Muestra el **Total a cobrar**.
   - Campo **"Efectivo recibido"**.
   - Teclado numérico en pantalla.
   - Botones rápidos: el total exacto, 100, 200, 500, 1000.
   - Indicador de **Cambio** que se actualiza al instante.

3. Escribe o pulsa el monto que te dieron.
4. Si el cambio es correcto, pulsa **"Confirmar pago"**.
5. Se genera el ticket de pago, se imprime (si tienes impresora) y el pedido
   pasa a **ENTREGADO**.

> 💡 **Truco**: los botones rápidos (100, 200, 500) aceleran el cobro cuando
> el cliente paga con billetes redondos. El botón del **total exacto** es útil
> cuando paga justo.

### 8.2 Cobrar con tarjeta o transferencia

El diálogo asume efectivo. Para otros métodos:

1. Cobra en tu datáfono / transferencia habitual.
2. En BomApettite, pulsa **"Cobrar"** → escribe el monto → **"Confirmar pago"**.
3. El sistema registra el pedido como cobrado sin importar el método real.

El ticket del cliente dice "TOTAL" sin especificar el método. Si necesitas
discriminar (efectivo vs tarjeta), hazlo en tu contabilidad aparte.

### 8.3 Qué pasa si el cliente no tiene suficiente efectivo

El diálogo muestra **"⚠ El efectivo recibido es insuficiente"** y bloquea la
confirmación. No puedes cerrar el pedido hasta que el monto recibido sea
mayor o igual al total.

---

## 9. Impresora térmica

### 9.1 Qué necesitas

- Una impresora térmica de **58mm u 80mm** compatible con ESC/POS
  (Xprinter, Epson TM, Star, Bixolon, etc.).
- Conectada por **USB** o **red (Ethernet/WiFi)** al PC.
- Para USB en Linux: `pip install pyusb` + estar en el grupo `lp`.
- Para USB en Windows: instalar los **drivers del fabricante**.

### 9.2 Configurar

1. Ve a **⚙️ Configuración → Impresora térmica**.
2. Pulsa **"Configurar…"**.
3. Elige el **tipo**:

   - **Sin impresora**: no imprime (solo guarda `.txt`).
   - **Red**: la impresora está en tu red WiFi/Ethernet.
   - **USB**: conectada por cable USB.
   - **CUPS**: tienes la impresora configurada en el sistema operativo.

4. Rellena según el tipo:

   **Red**:
   - IP de la impresora: la que le asignó tu router (ej: `192.168.1.50`).
   - Puerto: `9100` por defecto (es el estándar ESC/POS raw).

   **USB**:
   - Pulsa **"Detectar"**. Si encuentra la impresora, rellena el VID y PID.
   - Si no la detecta, pide a soporte los IDs del fabricante (vienen en el
     manual de la impresora).

   **CUPS**:
   - Deja la cola en blanco para usar la predeterminada, o pon el nombre exacto
     (`lpstat -p` te lo dice).

5. Pulsa **"Imprimir ticket de prueba"**.

   - ✅ **Si imprime**: verás *"✓ Enviado a CUPS"* o *"✓ Ticket impreso"*.
   - ❌ **Si falla**: el mensaje te dice qué pasó.

6. Pulsa **OK** para guardar. Vuelve a **Configuración** y guarda todo.

### 9.3 Auto-impresión

En la misma sección verás dos casillas:

- **"Imprimir automáticamente al llegar un pedido (cocina)"**: cada vez que
  entra un pedido, sale el ticket de cocina. **Recomendado activarlo**.
- **"Imprimir al marcar como entregado (cliente)"**: cuando cierras el pedido,
  sale el ticket del cliente (con precios). Opcional.

### 9.4 Problemas comunes

- **No imprime por red**: verifica `ping 192.168.1.50` desde el PC.
- **No imprime por USB en Linux**: `sudo usermod -aG lp $USER` y cerrar sesión.
- **No imprime por CUPS**: `lpstat -p` debe listar tu impresora.
- **Imprime caracteres raros**: la impresora no soporta UTF-8. Cambia a una
  impresora ESC/POS estándar o configura tu CUPS con la codepage correcta.

> **Nota**: aunque la impresora falle, el ticket **siempre** se guarda como
> `.txt` en `assets/tickets/`. Puedes imprimirlo manualmente desde el
> explorador de archivos.

---

## 10. Dashboard y reportes

### 10.1 Dashboard (tiempo real)

Pestaña **📊 Dashboard**. Se actualiza cada 15 segundos.

Muestra:

- **💰 Ingresos**: total del período seleccionado.
- **📦 Pedidos**: cuántos pedidos entregados.
- **📊 Ticket promedio**: ingresos / pedidos.
- **🏆 Producto estrella**: el más vendido.
- **Ventas por hora**: gráfico de barras (buckets de 2 horas).
- **Ventas por categoría**: gráfico de torta.

Selector de período: **Hoy**, **Últimos 7 días**, **Últimos 30 días**.

> 💡 **Truco**: al cerrar el día, mira "Hoy" antes de apagar. Es tu resumen
> operativo de la jornada.

### 10.2 Reportes (exportables)

Pestaña **📈 Reportes**. Tiene:

- Selector de período (Hoy / 7 días / 30 días / Personalizado).
- Resumen numérico (pedidos, ingresos, ticket promedio).
- Tres botones de exportación:
  - **Excel** (multi-hoja: Resumen, Pedidos, Productos).
  - **CSV** (una fila por pedido).
  - **JSON** (todo el detalle).

Al pulsar cualquier botón, se abre el selector de archivo. El reporte se
guarda donde tú elijas.

### 10.3 Atajo: exportar el reporte de hoy

**Archivo → Exportar reporte de hoy…** (o `Ctrl+E`) → abre el diálogo de
guardado con el reporte Excel del día.

Ideal para cerrar caja rápido cada noche.

---

## 11. Modo "Para llevar"

Si tienes clientes que piden sin sentarse (mostrador, delivery en el local),
tienes un **QR especial** que abre la carta sin mesa física.

### 11.1 Cómo activarlo

1. Ve a **🪑 Mesas y QR**.
2. Pulsa **"QR Para llevar"**.
3. Aparece el QR con URL `http://IP:8000/?rapido=1`.
4. Imprímelo y pégalo en la caja, en el mostrador o en la puerta.

### 11.2 Qué pasa

- El cliente escanea el QR "Para llevar".
- En la carta, el badge superior dice **"Para llevar"** en lugar de "Mesa N".
- Pide normalmente.
- El pedido llega al panel como **`#N · Para llevar`**.
- Lo cobras y cierras igual que cualquier otro.

### 11.3 Diferencias con una mesa

- No ocupa una mesa física.
- No puedes eliminar la mesa "Para llevar" (es del sistema).
- No afecta a los reportes por mesa (aparece como "Para llevar").

---

## 12. Qué ve el cliente en su móvil

Cuando el cliente escanea el QR:

1. **Header**: logo, nombre del local, eslogan, badge "Mesa N" arriba a la
   derecha.
2. **Mensaje de bienvenida** (si lo configuraste).
3. **Buscador** y **chips de categorías**.
4. **Menú por categorías**: cada plato con imagen, nombre, descripción, precio
   y botón **"Añadir"**.
5. **Barra flotante inferior**: "Ver pedido · N · $X.XX" cuando añade algo.
6. **Drawer del carrito**: lista con cantidades ajustables, campo de notas
   para la cocina, botón "Enviar pedido".
7. **Success overlay** después de enviar: "¡Pedido enviado!".
8. **Banner de estado**: debajo del header, ve *"Pendiente… → Preparando… →
   Listo"* actualizado cada 5 s.
9. **Footer**: contacto (dirección, teléfonos, email) y redes sociales.

**El cliente no necesita hacer login, ni instalar app, ni registrarse**. Solo
escanea el QR y pide.

---

## 13. Respaldos

### 13.1 Dónde están los datos

Todo vive en **una sola carpeta**:

- **Linux**: `~/.config/bomapettite/`
- **Windows**: `%APPDATA%\BomApettite\` (ej: `C:\Users\TuUsuario\AppData\Roaming\BomApettite\`)
- **macOS**: `~/Library/Application Support/BomApettite/`

Contiene:

- `bomapettite.db` — base de datos (pedidos, productos, mesas).
- `config.json` — configuración del local.
- `assets/` — logos, imágenes, QRs, sonidos, tickets.
- `exports/` — reportes generados.
- `logs/` — archivos de log (opcional respaldar).

### 13.2 Cómo respaldar (manual)

**La forma más simple**: copia esa carpeta completa a un USB o a tu nube.
Hazlo **con la app cerrada**.

```bash
# Linux / macOS
cp -r ~/.config/bomapettite ~/backups/bomapettite_$(date +%Y%m%d)
```

```powershell
# Windows (PowerShell)
Copy-Item "$env:APPDATA\BomApettite" `
          "$env:USERPROFILE\backups\bomapettite_$(Get-Date -Format yyyyMMdd)" -Recurse
```

### 13.3 Cómo respaldar (automático)

El repo incluye scripts de respaldo en `docs/backup.md`. Configúralo con
`cron` (Linux/macOS) o el Programador de Tareas (Windows) para que corra
cada noche a las 3 AM.

### 13.4 Cómo restaurar

1. Cierra la app.
2. Renombra la carpeta actual (por si acaso):
   ```bash
   mv ~/.config/bomapettite ~/.config/bomapettite_old
   ```
3. Descomprime tu backup en la misma ubicación.
4. Abre la app.

**Frecuencia recomendada**: respaldo **diario**. Un restaurante sin backup
puede perder semanas de historial si el disco se rompe.

---

## 14. Apagar y cerrar el día

### 14.1 Cierre operativo

1. Verifica que no queden pedidos activos en **Pedidos**.
2. Ve a **Dashboard → Hoy** y anota el resumen del día (o exporta el reporte
   con `Ctrl+E`).
3. Cierra caja en tu contabilidad (BomApettite no maneja arqueo de caja).

### 14.2 Apagar la app

1. **Archivo → Salir** (o `Ctrl+Q`).
2. Si el servidor está activo, la app pregunta:
   > "El servidor está activo. ¿Detenerlo y salir?"
3. Pulsa **Sí**.

La app cierra el servidor limpiamente en 1-2 segundos. **No fuerces el cierre
con el Administrador de Tareas** mientras haya pedidos en proceso — SQLite
podría corromperse.

### 14.3 Apagar el PC

Espera a que la app cierre completamente antes de apagar el ordenador.

**Recomendación**: configura Windows/Linux para que **no suspenda** el PC
mientras la app está corriendo. En Windows: *Configuración → Sistema →
Inicio/apagado → Suspensión → Nunca*. En Linux: `systemctl mask sleep.target
suspend.target`.

Si el restaurante abre de 11:00 a 23:00, el PC debe estar encendido todo ese
tiempo sin dormir.

---

## 15. Preguntas frecuentes

### Los móviles no ven la carta

- ¿PC y móvil están en la **misma red WiFi**?
- ¿El router tiene **aislamiento de clientes** activado? Desactívalo.
- ¿El **firewall del PC** bloquea el puerto 8000? Abre el puerto.
- Verifica desde el propio PC: `curl http://localhost:8000/api/health`.

Detalle completo en `docs/troubleshooting.md`.

### El puerto 8000 está ocupado

- Cambia el puerto en **Configuración**.
- O libera el 8000: `lsof -i :8000` (Linux/Mac) o `netstat -ano | findstr :8000`
  (Windows).

### El QR escanea pero da 404

- El QR apunta a una mesa que ya no existe. Ve a **Mesas y QR** y regenera el
  QR de esa mesa. Si la mesa ya no está, crea una nueva.

### Los cambios en Configuración no se ven en la web

- Recarga con `Ctrl+Shift+R` en el móvil (o mantener pulsado el botón de
  recargar → "Recargar sin caché").
- Algunos navegadores (Safari iOS) cachean agresivamente.

### El sonido de nuevo pedido no suena

- Coloca `new_order.wav` en `~/.config/bomapettite/assets/sounds/`.
- Sin archivo, el sistema solo hace el beep del sistema.

### La impresora no imprime

- Revisa la [sección 9.4](#94-problemas-comunes).
- El ticket **siempre** se guarda como `.txt` en `assets/tickets/`.

### Perdí la base de datos

- Restaura desde tu último backup (ver [sección 13](#13-respaldos)).
- Si no tienes backup: renombra `bomapettite.db` a `.bak` y arranca — se crea
  una nueva, vacía.

### Cómo migro a otro PC

1. Copia la carpeta de datos completa del PC viejo.
2. Instala BomApettite en el PC nuevo (no lo arranques).
3. Reemplaza la carpeta de datos.
4. Arranca.

---

## 16. Atajos de teclado

### En la app de escritorio

| Atajo | Acción |
|-------|--------|
| `Ctrl+E` | Exportar reporte del día |
| `Ctrl+Q` | Salir |
| `Ctrl+Shift+S` | Iniciar / Detener servidor |
| `Ctrl+W` | Abrir carta en navegador |
| `Ctrl+1` … `Ctrl+6` | Cambiar a la pestaña 1..6 |
| `F1` | Abrir documentación |

### En la carta móvil

| Gesto | Acción |
|-------|--------|
| Swipe horizontal en los chips | Deslizar categorías |
| Doble tap en la imagen de un plato | (Próxima versión) |
| `Escape` en el drawer | Cerrar carrito |

---

## 17. Glosario

| Término | Significado |
|---------|-------------|
| **Pedido** | Una orden concreta de un cliente (puede tener varios platos). |
| **Detalle** | Un plato concreto dentro de un pedido (cantidad + precio). |
| **Mesa** | Un punto físico con un QR único. |
| **Para llevar** | Mesa virtual para pedidos sin mesa física. |
| **QR** | Código cuadrado que se escanea con la cámara del móvil. |
| **Carta móvil** | La página web que ve el cliente al escanear el QR. |
| **Ticket** | Comprobante en papel de cocina, cliente o pago. |
| **Dashboard** | Panel con gráficos y métricas en tiempo real. |
| **Reporte** | Exportación de datos históricos a Excel/CSV/JSON. |
| **Puerto** | Número que identifica el servidor en la red. `8000` por defecto. |
| **Backup** | Copia de seguridad de todos tus datos. |

---

## Soporte

- **Documentación técnica**: `docs/arquitectura.md`
- **Problemas comunes**: `docs/troubleshooting.md`
- **API**: `docs/API.md`
- **Backup**: `docs/backup.md`
- **GitHub**: [github.com/Dragoland/bom-apettite](https://github.com/Dragoland/bom-apettite)
- **Telegram**: [@Dragoland_OP](https://t.me/Dragoland_OP)
- **Email**: en el perfil de GitHub

---

*Última actualización: Diciembre 2026 · BomApettite 3.0*

---

## Resumen de lo que incluye el manual

| Sección | Contenido |
|---------|-----------|
| 1 | Qué es, qué necesitas, qué NO necesitas |
| 2 | Instalación paso a paso (Win/Mac/Linux) |
| 3 | Primer arranque, servidor automático, puerto |
| 4 | Configurar local (identidad, logo, redes, moneda, color) |
| 5 | Crear mesas, imprimir QR, renombrar, eliminar |
| 6 | Categorías, productos, imágenes, activar/desactivar |
| 7 | Monitorear pedidos, cambiar estados, cancelar |
| 8 | Cobrar en efectivo, calcular cambio |
| 9 | Impresora térmica (red/USB/CUPS), auto-impresión |
| 10 | Dashboard con gráficos, reportes exportables |
| 11 | Modo "Para llevar" |
| 12 | Qué ve el cliente en su móvil |
| 13 | Respaldos (manual + automático) |
| 14 | Cierre operativo del día |
| 15 | FAQ (8 preguntas reales) |
| 16 | Atajos de teclado |
| 17 | Glosario |
