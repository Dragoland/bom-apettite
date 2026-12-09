# Solución de problemas

Los 12 problemas más comunes en producción y cómo resolverlos.

---

## Los móviles no ven la carta

Síntoma: escanean el QR y el navegador dice "no se puede acceder al sitio".

1. **Misma red**: PC y móvil deben estar en la misma WiFi. Las redes "Invitados"
   a menudo están aisladas del resto. Usa la principal.
2. **AP isolation**: algunos routers tienen "aislamiento de clientes" / "AP isolation"
   activado por defecto. Desactívalo en la admin del router.
3. **Firewall del PC**:
   - **Windows**: abre el puerto 8000 en el Firewall de Windows Defender
     (*Regla de entrada → TCP → puerto 8000 → Permitir*).
   - **Linux con ufw**: `sudo ufw allow 8000/tcp`
   - **macOS**: Preferencias → Seguridad → Firewall → opciones → permitir Python.
4. **Verificar desde el propio PC**:
   ```bash
   curl http://localhost:8000/api/health
   # {"status":"ok","local":"BomApettite"}
   ```
   Si esto funciona pero desde el móvil no, es firewall o AP isolation.

---

## El puerto 8000 está ocupado

Síntoma: al arrancar el servidor, error `Address already in use`.

1. Cambia el puerto en **Configuración → Puerto del servidor** (1024-65535) y guarda.
2. O libera el puerto:
   ```bash
   # Linux / macOS
   lsof -i :8000 | grep LISTEN
   kill -9 <PID>

   # Windows
   netstat -ano | findstr :8000
   taskkill /PID <PID> /F
   ```

---

## El QR escanea pero da 404

Síntoma: la URL abre pero la carta no carga.

1. **Verifica que el servidor está activo**: en el header debe decir
   `● Servidor activo`.
2. **Verifica que la mesa existe**: en **Mesas y QR**, la mesa debe aparecer
   con su QR. Si la borraste, regenera el QR con la nueva.
3. **Verifica el ID del QR**: el QR contiene `?mesa=N`. Si renombraste o
   recreaste la mesa y el QR es viejo, regenéralo.

---

## Los cambios en Configuración no aparecen en la web

Síntoma: cambias el teléfono / logo / color, guardas, recargas, sigue igual.

1. **Ctrl+Shift+R** (o mantener el botón de recargar en el móvil → "recargar sin caché").
2. Si sigue igual, cierra y reabre la app. Los endpoints `/api/config` y
   `/api/menu` ya están con `Cache-Control: no-store`, pero algunos navegadores
   móviles (Safari iOS) son agresivos con la caché.
3. Verifica que efectivamente se guardó abriendo `~/.config/bomapettite/config.json`
   y buscando el campo.

---

## El sonido de nuevo pedido no suena

Síntoma: llega un pedido, no se oye nada.

1. **Falta el archivo**: coloca `new_order.wav` (o `.mp3`, `.ogg`) en
   `~/.config/bomapettite/assets/sounds/`. Sin archivo, cae al beep del sistema.
2. **Backend de audio caído en Linux**: si usas PulseAudio/PipeWire, verifica
   que `pactl info` funcione. Sin backend, `QSoundEffect` falla silenciosamente
   y cae al beep.
3. **Volumen del sistema**: el `QSoundEffect` está al 90%. Verifica que el
   sistema no esté muteado.
4. **Verifica el log**: `~/.config/bomapettite/logs/app.log` debe decir
   `Sonido 'new_order' registrado desde new_order.wav` al arrancar. Si dice
   `Sin archivo de sonido para 'new_order'`, falta el archivo.

---

## El logo no aparece en la carta

Síntoma: en Configuración elegiste logo, pero en la web no se ve.

1. **Debe elegirse desde Configuración → "Elegir…"**, no arrastrando el
   archivo a `assets/`. El diálogo copia a `assets/logo.png` y actualiza
   `logo_path` en `config.json`.
2. **Verifica el archivo**: `ls ~/.config/bomapettite/assets/logo.*`
   Debe existir.
3. **Cache del móvil**: Ctrl+Shift+R.
4. **Endpoint `/logo`**: prueba `curl http://IP:8000/logo -I` desde el PC.
   Debe responder `200 OK`. Si da `404`, el archivo no existe o `logo_path`
   apunta mal.

---

## La base de datos se corrompió

Síntoma: al arrancar, SQLAlchemy lanza `database disk image is malformed`.

1. **Cierra la app**.
2. Mueve el archivo corrupto:
   ```bash
   mv ~/.config/bomapettite/bomapettite.db ~/.config/bomapettite/bomapettite.db.bak
   ```
3. Arranca de nuevo. Se crea una DB vacía (con la mesa "Para llevar").
4. Recupera lo que puedas del `.bak` con
   [sqlite3](https://www.sqlite.org/cli.html) o `sqlite-recover`.

**Causa típica**: apagón mientras SQLite estaba escribiendo. Mitigación:
UPS o apagado limpio. SQLite en modo WAL es resistente, pero no inmune.

---

## La impresora no imprime

Síntoma: configuras la impresora, le das a "Probar", no imprime.

1. **Red**: verifica que `ping IP` responda. Muchas impresoras térmicas usan el
   puerto **9100** (ESC/POS raw). Si el router o firewall lo bloquean, no conectará.
2. **USB**: en Linux necesitas `pip install pyusb` y estar en el grupo `lp`
   (`sudo usermod -aG lp $USER`, luego cerrar sesión). En Windows necesitas
   los drivers del fabricante.
3. **CUPS**: verifica que `lp` esté instalado:
   ```bash
   which lp
   lpstat -p
   ```
   Si no hay cola configurada, `lp` no sabrá a dónde enviar.
4. **El ticket siempre se guarda**: aunque falle la impresión, el `.txt` queda en
   `~/.config/bomapettite/assets/tickets/pedido_N_cocina.txt`. Puedes imprimirlo
   manualmente desde el explorador.

---

## El servidor se cae al cerrar la app

Síntoma: al pulsar "Salir" con el servidor activo, tarda 5 s y hace timeout.

1. **Es normal** si hay requests en vuelo (cliente enviando un pedido justo
   en ese momento). El `stop_gracefully` espera hasta 5 s.
2. Si **siempre** tarda los 5 s, algún cliente está poleando (`/api/pedido/{id}`).
   Cierra las pestañas del navegador en los móviles. Es aceptable, pero
   molesto.
3. **Nunca** se debe matar el proceso con `kill -9` mientras el servidor
   escribe. SQLite puede corromperse.

---

## El modo "Para llevar" no aparece

Síntoma: pulsas "QR Para llevar" en Mesas y QR, y no hace nada.

1. **La mesa virtual `numero=0`** se crea automáticamente en `init_db()`.
   Si borraste la DB y la recreaste, debería reaparecer.
2. **Si eliminaste la mesa "Para llevar"** con SQL directo:
   ```bash
   sqlite3 ~/.config/bomapettite/bomapettite.db
   INSERT INTO mesas (numero, nombre, activa, created_at)
   VALUES (0, 'Para llevar', 1, datetime('now'));
   .quit
   ```
3. Reinicia la app tras el INSERT manual.

---

## El QR se ve cada vez más chico con muchas mesas

**Resuelto en v3.0**. Si ves QRs comprimidos:

1. Verifica que estás en v3.0:
   ```bash
   python -c "import bomapettite; print(bomapettite.__version__)"
   ```
2. En `ui/tabs/mesas.py`, la tarjeta debe tener `setMinimumHeight(200)` y
   `setSizePolicy(Expanding, Fixed)`. Si falta, el layout te está comprimiendo.
3. Con muchas mesas, la lista debe hacer **scroll vertical**, no encogerse.

---

## La letra se ve muy chica o muy grande

1. Ve a **Configuración → Apariencia → Tamaño de fuente**.
2. Rango válido: **10-20 px**. Recomendado: 13.
3. Cambia, guarda, y la app se re-renderiza al instante.
4. La carta móvil tiene su propio tamaño (depende del navegador del cliente),
   este ajuste solo afecta al desktop.
