# Respaldo y restauración

Toda la información de BomApettite vive en **una sola carpeta**.

## Qué respaldar

Copia la carpeta completa de datos del usuario:

| SO | Ruta |
|----|------|
| Linux | `~/.config/bomapettite/` |
| Windows | `%APPDATA%\BomApettite\` (ej: `C:\Users\TuUsuario\AppData\Roaming\BomApettite\`) |
| macOS | `~/Library/Application Support/BomApettite/` |

Dentro encontrarás:

```
bomapettite.db      ← base de datos (pedidos, productos, mesas)
config.json         ← ajustes del local
assets/
  logo.png          ← logo copiado
  product_images/   ← imágenes de productos
  qr_codes/         ← PNGs de QR por mesa
  sounds/           ← new_order.wav, pedido_listo.wav (opcional)
  icon.png          ← icono de la bandeja (opcional)
  tickets/          ← tickets .txt históricos
exports/            ← reportes generados
logs/               ← logs (puedes omitirlo, es solo diagnóstico)
```

**Tamaño típico**: 5-50 MB dependiendo de cuántas imágenes de producto tengas.
La DB sola pesa pocos MB con años de historial.

## Cómo respaldar

### Manual (recomendado)

1. **Cierra la app** (para que SQLite no tenga locks).
2. Copia la carpeta:

   **Linux/macOS:**
   ```bash
   cp -r ~/.config/bomapettite ~/backup_bomapettite_$(date +%Y%m%d)
   ```

   **Windows (PowerShell):**
   ```powershell
   Copy-Item -Path "$env:APPDATA\BomApettite" `
             -Destination "$env:USERPROFILE\backup_bomapettite_$(Get-Date -Format yyyyMMdd)" `
             -Recurse
   ```

3. Comprime el resultado y guárdalo fuera del PC (USB, nube).

### Script automatizado (Linux/macOS)

```bash
#!/bin/bash
# guardar como ~/backup_bomapettite.sh
set -euo pipefail

FECHA=$(date +%Y%m%d_%H%M)
ORIGEN="$HOME/.config/bomapettite"
DESTINO="$HOME/backups/bomapettite_$FECHA.tar.gz"

mkdir -p "$HOME/backups"

# Solo si la app está cerrada (heurística: no hay proceso python)
if pgrep -f "bomapettite" > /dev/null; then
  echo "⚠ La app está corriendo. Ciérrala antes de respaldar." >&2
  exit 1
fi

tar -czf "$DESTINO" -C "$(dirname "$ORIGEN")" "$(basename "$ORIGEN")"
echo "✓ Backup: $DESTINO ($(du -h "$DESTINO" | cut -f1))"

# Retener solo los últimos 30
ls -1t "$HOME/backups"/bomapettite_*.tar.gz 2>/dev/null \
  | tail -n +31 | xargs -r rm
```

`chmod +x ~/backup_bomapettite.sh` y añádelo a `cron`:

```cron
0 3 * * * /home/tu_usuario/backup_bomapettite.sh
```

### Script automatizado (Windows)

Guarda esto como `backup_bomapettite.ps1`:

```powershell
$Fecha = Get-Date -Format "yyyyMMdd_HHmm"
$Origen = "$env:APPDATA\BomApettite"
$Destino = "$env:USERPROFILE\backups\bomapettite_$Fecha.zip"

if (Get-Process -Name "python*" -ErrorAction SilentlyContinue) {
    Write-Host "Advertencia: hay procesos de Python corriendo." -ForegroundColor Yellow
}

New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\backups" | Out-Null
Compress-Archive -Path $Origen -DestinationPath $Destino -Force

Write-Host "Backup: $Destino" -ForegroundColor Green

# Retener los últimos 30
Get-ChildItem "$env:USERPROFILE\backups\bomapettite_*.zip" |
    Sort-Object LastWriteTime -Descending |
    Select-Object -Skip 30 |
    Remove-Item
```

En el Programador de Tareas: tarea diaria a las 03:00.

## Cómo restaurar

1. **Cierra la app**.
2. Renombra la carpeta actual (por si acaso):
   ```bash
   mv ~/.config/bomapettite ~/.config/bomapettite_old
   ```
3. Descomprime tu backup:
   ```bash
   tar -xzf ~/backups/bomapettite_20250101_0300.tar.gz -C ~/.config/
   ```
   **Windows:** extrae el `.zip` a `%APPDATA%\`.
4. Arranca la app. Debería cargar todos los datos.

### Restaurar solo la DB

Si solo quieres recuperar pedidos/productos pero conservar la config actual:

1. Cierra la app.
2. Copia solo `bomapettite.db` desde el backup:
   ```bash
   cp ~/backups/bomapettite_old/bomapettite.db ~/.config/bomapettite/
   ```
3. Arranca.

### Restaurar solo la config

1. Cierra la app.
2. Copia `config.json`:
   ```bash
   cp ~/backups/bomapettite_old/config.json ~/.config/bomapettite/
   ```
3. Arranca.

## Casos especiales

### Migrar a otro PC

1. En el PC viejo, cierra la app y copia toda la carpeta.
2. En el PC nuevo, instala BomApettite pero **no lo arranques**.
3. Reemplaza la carpeta de datos con la copia.
4. Arranca. El sistema usa la misma DB y config.

### Volver a empezar de cero

Borra la carpeta o renómbrala:
```bash
mv ~/.config/bomapettite ~/.config/bomapettite_viejo
```
Arranca. Se crea todo vacío (con la mesa "Para llevar").

### Recuperar después de corrupción de SQLite

Si `bomapettite.db` da error `database disk image is malformed`:

1. Renómbralo a `.bak`.
2. Arranca la app (crea DB vacía).
3. Intenta recuperar del `.bak`:
   ```bash
   sqlite3 bomapettite.db.bak ".recover" | sqlite3 bomapettite.db
   ```
   Si `.recover` no está disponible, prueba `.dump`.

## Recomendaciones

- **Backup diario**: un restaurante pierde ~1-3 días de historial si no respalda.
- **Backup externo**: guarda al menos uno fuera del PC (USB, Google Drive,
  Dropbox). Si el PC se rompe, el backup local se va con él.
- **Verifica el backup**: una vez al mes, intenta restaurar en una máquina
  de prueba para asegurar que los archivos son legibles.
- **Antes de actualizar BomApettite**: haz un backup. Aunque la DB es
  compatible entre versiones 3.x, un backup de 2 minutos ahorra horas.
