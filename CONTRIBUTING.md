# Contribuir a BomApettite

## Setup

    git clone https://github.com/Dragoland/bom-apettite.git
    cd bom-apettite
    python -m venv .venv && source .venv/bin/activate
    pip install -e ".[dev]"
    pip install httpx

## Antes de enviar un PR

    make lint     # ruff check .
    make test     # pytest

Ambos deben pasar sin errores. Los PRs que rompan la CI no se revisan.

## Estilo

- `ruff` con la configuración de `pyproject.toml`.
- Commits en formato [Conventional Commits](https://www.conventionalcommits.org/es/):
  `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`.

## Reportar un bug

Abre un issue con:
- SO y versión de Python.
- Pasos para reproducir.
- Traceback completo (está en `~/.config/bomapettite/logs/app.log`).