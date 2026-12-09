"""Tests de generación de QR."""

from __future__ import annotations

from bomapettite.core.qr import generar_qr_mesa, url_carta


def test_url_carta():
    assert url_carta("192.168.1.10", 8000, 5) == "http://192.168.1.10:8000/?mesa=5"


def test_generar_qr_basico(tmp_path):
    salida = tmp_path / "mesa_001.png"
    ruta = generar_qr_mesa(1, "http://192.168.1.10:8000/?mesa=1", salida=salida)
    assert ruta.exists()
    assert ruta.stat().st_size > 200


def test_generar_qr_con_leyenda(tmp_path):
    salida = tmp_path / "mesa_002.png"
    ruta = generar_qr_mesa(
        2, "http://192.168.1.10:8000/?mesa=2",
        nombre="Terraza", salida=salida,
    )
    assert ruta.exists()
    # Con leyenda debería pesar más
    sin = tmp_path / "mesa_003.png"
    generar_qr_mesa(3, "http://192.168.1.10:8000/?mesa=3", salida=sin)
    assert ruta.stat().st_size > sin.stat().st_size