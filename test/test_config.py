"""Tests de la validación de Settings."""

from __future__ import annotations

from bomapettite import config as cfg


def test_settings_defaults():
    s = cfg.Settings()
    assert s.moneda == "$"
    assert s.puerto == 8000
    assert 1024 <= s.puerto <= 65535
    assert s.color_primario.startswith("#")


def test_settings_moneda_invalida():
    s = cfg.Settings(moneda="XXX")
    assert s.moneda == "$"


def test_settings_puerto_fuera_rango():
    assert cfg.Settings(puerto=99999).puerto == 65535
    assert cfg.Settings(puerto=1).puerto == 1024
    assert cfg.Settings(puerto="no-numero").puerto == 8000


def test_settings_impuesto_acotado():
    assert cfg.Settings(impuesto=-5).impuesto == 0.0
    assert cfg.Settings(impuesto=200).impuesto == 100.0


def test_settings_color_invalido_cae_al_default():
    s = cfg.Settings(color_primario="#xxxxxx")
    assert s.color_primario == cfg.COLORES["Oro Cálido"]


def test_settings_logo_path_muerto_se_limpia():
    s = cfg.Settings(logo_path="/no/existe/nunca.png")
    assert s.logo_path == ""


def test_settings_window_size_corrupto():
    s = cfg.Settings(window_size="basura")
    assert s.window_size == [1280, 860]


def test_settings_impresora_tipo_invalido():
    s = cfg.Settings(impresora_tipo="magia")
    assert s.impresora_tipo == "ninguna"


def test_settings_impresora_puerto_acotado():
    assert cfg.Settings(impresora_puerto=-5).impresora_puerto == 1
    assert cfg.Settings(impresora_puerto=999999).impresora_puerto == 65535


def test_settings_roundtrip_save_load(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg.Paths, "CONFIG_FILE", tmp_path / "config.json")

    original = cfg.Settings(
        nombre_local="Test Local",
        moneda="€",
        facebook="https://facebook.com/test",
        puerto=8080,
    )
    original.save()

    loaded = cfg.Settings.load()
    assert loaded.nombre_local == "Test Local"
    assert loaded.moneda == "€"
    assert loaded.facebook == "https://facebook.com/test"
    assert loaded.puerto == 8080


def test_settings_load_archivo_corrupto(monkeypatch, tmp_path):
    malo = tmp_path / "config.json"
    malo.write_text("{esto no es json")
    monkeypatch.setattr(cfg.Paths, "CONFIG_FILE", malo)

    s = cfg.Settings.load()
    assert s.nombre_local == "BomApettite"


def test_public_dict_sin_logo():
    s = cfg.Settings()
    d = s.public_dict()
    assert d["logo_url"] is None
    assert "nombre_local" in d
    assert "moneda" in d
    # No expone campos internos
    assert "impresora_tipo" not in d
    assert "window_size" not in d


def test_public_dict_con_logo(tmp_path):
    logo = tmp_path / "logo.png"
    logo.write_bytes(b"\x89PNG fake")
    s = cfg.Settings(logo_path=str(logo))
    assert s.public_dict()["logo_url"] == "/logo"


def test_detect_local_ip_devuelve_string():
    ip = cfg.detect_local_ip()
    assert isinstance(ip, str)
    assert len(ip) > 0