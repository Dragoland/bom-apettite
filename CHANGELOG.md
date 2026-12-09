# Changelog

Todas las versiones notables de BomApettite.
Formato basado en [Keep a Changelog](https://keepachangelog.com/es/1.1.0/).
Versionado [SemVer](https://semver.org/lang/es/).

## [Unreleased]

### Added
- Impresión térmica ESC/POS con `python-escpos` y fallback a CUPS (`lp`).
- Autodetección de impresoras USB comunes.
- Mesa virtual "Para llevar" (`numero=0`) creada en `init_db()`.

### Fixed
- `sounds.py`: preload en el arranque para evitar race `setSource → play`.
- `sounds.py`: chequeo de `QSoundEffect.Status.Error` antes de `play()`.
- `sounds.py`: fallback a `QApplication.beep()` cuando el backend de audio cae.

## [3.0.0] - 2026-XX-XX

### Added
- Fusión v1 (UX rica) + v2 (arquitectura limpia).
- Buscador y filtros por categoría en carta móvil.
- Polling de estado de pedido desde el cliente (cada 5 s).
- Escape XSS (`esc`, `escAttr`, `safeUrl`, `socialUrl`) en toda la carta.
- QR con leyenda: nombre de mesa + URL debajo del código.
- Tickets con filename único (`pago_<pedido>_<timestamp>.txt`).
- Cart drawer con backdrop, Escape y focus trap.
- Paleta elegante: Oro Cálido, Cobre, Terracota, Burdeos, Verde Bosque, Azul Noche.
- Redes sociales (Facebook, Instagram, YouTube, Twitter) configurables.
- Doble teléfono (fijo y móvil) visible en el footer de la carta.

### Fixed
- Mount `/static` faltante → carta sin CSS/JS.
- Commits parciales en `POST /api/pedido` (validación previa de todos los productos).
- `_normalizar` con `date` → TypeError en Reportes.
- XSS reintroducido en `carta.js`.
- Propagación de `Settings` a tabs (`_on_settings_saved`).
- Notificaciones fantasma al arrancar la app.
- `ServidorThread.terminate()` reemplazado por `should_exit` + wait.
- Pedido detached en `cobrar` (ahora pasa `(id, total, mesa)` primitivos).
- Logo con path absoluto, no copiado.
- `self.window().statusBar()` reemplazado por Signal `mensaje`.
- Imágenes huérfanas de productos (copia al aceptar, borra al eliminar).
- Validación de nombre duplicado en menú.
- QR no regenerado al renombrar mesa.
- `except` solo `RuntimeError` en exportación.
- `tray.icon()` nulo (fallback a icono del sistema).
- `DetachedInstanceError` en Pedidos y Reportes (eager loading).
- `display: flex` ganaba sobre `[hidden]` en `.skeleton` y `.cart-bar`.
- "Efecto de carga fantasma" (fadeUp escalonado sobre el skeleton).
