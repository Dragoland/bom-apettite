.PHONY: help install dev test lint format clean build

help:
	@echo "Comandos disponibles:"
	@echo "  make install   Instalar dependencias base"
	@echo "  make dev       Instalar dependencias de desarrollo"
	@echo "  make test      Ejecutar la suite de tests"
	@echo "  make lint      Verificar estilo con ruff"
	@echo "  make format    Formatear con ruff"
	@echo "  make clean     Limpiar artefactos de build"
	@echo "  make build     Construir sdist + wheel"

install:
	pip install -e .

dev:
	pip install -e ".[dev]"
	pip install httpx

test:
	pytest -v

lint:
	ruff check .

format:
	ruff format .

clean:
	rm -rf build dist *.egg-info .pytest_cache .ruff_cache htmlcov .coverage
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name "*.egg-info" -exec rm -rf {} +

build: clean
	python -m build
