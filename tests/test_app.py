"""Pruebas de la interfaz con el motor de pruebas de Streamlit (sin navegador ni API real)."""

import json
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import api  # noqa: E402
from test_api import PLAN_VALIDO  # noqa: E402


@pytest.fixture
def app():
    return AppTest.from_file(str(RAIZ / "app.py"), default_timeout=15).run()


def test_entrada_vacia_muestra_aviso_y_no_llama_a_la_ia(app, monkeypatch):
    llamado = []
    monkeypatch.setattr(api.GeneradorPlanes, "generar_plan", lambda *a, **k: llamado.append(1))
    app.button[0].click().run()
    assert any("objetivo" in w.value for w in app.warning)
    assert not app.exception
    assert not llamado


def test_sin_clave_muestra_error_claro(app, monkeypatch):
    monkeypatch.setattr(api, "obtener_api_key", lambda: None)
    app.text_area[0].set_value("Quiero ganar fuerza")
    app.button[0].click().run()
    assert any("GEMINI_API_KEY" in e.value for e in app.error)


def test_plan_exitoso_se_muestra_en_pantalla(app, monkeypatch):
    monkeypatch.setattr(api, "obtener_api_key", lambda: "clave-falsa")

    def falso(self, perfil):
        plan = api.PlanEntrenamiento.model_validate(PLAN_VALIDO)
        return api.ResultadoIA(plan, api.construir_prompt_usuario(perfil), json.dumps(PLAN_VALIDO), 1)

    monkeypatch.setattr(api.GeneradorPlanes, "generar_plan", falso)
    app.text_area[0].set_value("Quiero ganar fuerza")
    app.button[0].click().run()
    assert not app.exception
    assert any("Plan de 2 días" in i.value for i in app.info)
    assert any("Día 1" in e.label for e in app.expander)


def test_error_de_la_ia_se_muestra_sin_romper_la_app(app, monkeypatch):
    monkeypatch.setattr(api, "obtener_api_key", lambda: "clave-falsa")

    def falla(self, perfil):
        raise api.ErrorIA("La clave API fue rechazada", "detalle técnico")

    monkeypatch.setattr(api.GeneradorPlanes, "generar_plan", falla)
    app.text_area[0].set_value("Quiero ganar fuerza")
    app.button[0].click().run()
    assert not app.exception
    assert any("rechazada" in e.value for e in app.error)


def test_sesion_sin_ejercicios_no_rompe_la_app(app, monkeypatch):
    monkeypatch.setattr(api, "obtener_api_key", lambda: "clave-falsa")
    plan_raro = {**PLAN_VALIDO, "sesiones": [{**PLAN_VALIDO["sesiones"][0], "ejercicios": []}]}

    def falso(self, perfil):
        plan = api.PlanEntrenamiento.model_validate(plan_raro)
        return api.ResultadoIA(plan, "prompt", json.dumps(plan_raro), 1)

    monkeypatch.setattr(api.GeneradorPlanes, "generar_plan", falso)
    app.text_area[0].set_value("Quiero ganar fuerza")
    app.button[0].click().run()
    assert not app.exception
    assert any("no incluyó ejercicios" in c.value for c in app.caption)
