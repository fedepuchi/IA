"""Pruebas automáticas SIN conexión real: se usa un cliente falso en lugar de Groq."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from groq import APIConnectionError, AuthenticationError, NotFoundError, RateLimitError
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from api import MAX_INTENTOS, ErrorIA, GeneradorPlanes, extraer_json  # noqa: E402
from schemas import PerfilUsuario  # noqa: E402

PLAN_VALIDO = {
    "resumen_general": "Plan de 2 días para empezar.",
    "sesiones": [
        {
            "nombre_sesion": "Día 1",
            "tipo_entrenamiento": "fuerza",
            "duracion_total_aproximada": "45 minutos",
            "intensidad_sesion": "media",
            "ejercicios": [
                {"nombre": "Sentadilla", "series": 3, "repeticiones": 10, "descanso_segundos": 60, "intensidad": "media"}
            ],
        }
    ],
    "recomendaciones_seguridad": ["Calienta antes de entrenar."],
}


def perfil(**cambios) -> PerfilUsuario:
    datos = dict(
        altura_cm=170, peso_kg=70, edad=25, genero="masculino", experiencia="principiante",
        dias_por_semana=2, minutos_por_sesion=45, objetivo="Ganar condición física", limitaciones="",
    )
    datos.update(cambios)
    return PerfilUsuario(**datos)


class ClienteFalso:
    """Imita client.chat.completions.create(...) devolviendo respuestas o lanzando errores en orden."""

    def __init__(self, *respuestas, finish_reason="stop"):
        self.respuestas = list(respuestas)
        self.llamadas = []
        self.finish_reason = finish_reason
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.llamadas.append(kwargs)
        r = self.respuestas.pop(0)
        if isinstance(r, Exception):
            raise r
        mensaje = SimpleNamespace(content=r)
        return SimpleNamespace(choices=[SimpleNamespace(message=mensaje, finish_reason=self.finish_reason)])


def generador(*respuestas, **kw) -> tuple[GeneradorPlanes, ClienteFalso]:
    cliente = ClienteFalso(*respuestas, **kw)
    return GeneradorPlanes("clave-falsa", cliente=cliente), cliente


def error_http(clase, codigo):
    req = httpx.Request("POST", "https://api.groq.com/x")
    return clase("mensaje del proveedor", response=httpx.Response(codigo, request=req), body=None)


# ---------- Perfil de entrada ----------

def test_objetivo_vacio_es_invalido():
    with pytest.raises(ValidationError):
        perfil(objetivo="   ")


def test_valores_fuera_de_rango_son_invalidos():
    with pytest.raises(ValidationError):
        perfil(altura_cm=20)
    with pytest.raises(ValidationError):
        perfil(dias_por_semana=9)


def test_imc_se_calcula_en_python():
    assert perfil(altura_cm=180, peso_kg=81).imc == 25.0


# ---------- Flujo con la IA (simulada) ----------

def test_respuesta_valida_en_el_primer_intento():
    gen, cliente = generador(json.dumps(PLAN_VALIDO))
    resultado = gen.generar_plan(perfil())
    assert resultado.intentos == 1
    assert resultado.plan.sesiones[0].ejercicios[0].nombre == "Sentadilla"
    llamada = cliente.llamadas[0]
    assert llamada["messages"][0]["role"] == "system"
    assert "Ganar condición física" in llamada["messages"][1]["content"]  # el dato del usuario viaja a la IA


def test_json_con_texto_alrededor_se_extrae():
    gen, _ = generador("Claro, aquí está:\n" + json.dumps(PLAN_VALIDO) + "\n¡Éxito!")
    assert gen.generar_plan(perfil()).plan.resumen_general.startswith("Plan de 2")


def test_se_corrige_tras_una_respuesta_invalida():
    gen, cliente = generador("esto no es json", json.dumps(PLAN_VALIDO))
    resultado = gen.generar_plan(perfil())
    assert resultado.intentos == 2
    # El segundo intento incluye el mensaje de corrección
    assert "no cumple el formato" in cliente.llamadas[1]["messages"][-1]["content"]


def test_json_que_no_cumple_el_esquema_se_reintenta():
    incompleto = json.dumps({"resumen_general": "sin sesiones"})
    gen, _ = generador(incompleto, json.dumps(PLAN_VALIDO))
    assert gen.generar_plan(perfil()).intentos == 2


def test_respuesta_vacia_agota_los_intentos():
    gen, cliente = generador(*[""] * MAX_INTENTOS)
    with pytest.raises(ErrorIA, match="JSON válido"):
        gen.generar_plan(perfil())
    assert len(cliente.llamadas) == MAX_INTENTOS


def test_respuesta_cortada_por_longitud():
    gen, _ = generador('{"resumen_general": "cort', finish_reason="length")
    with pytest.raises(ErrorIA, match="se cortó"):
        gen.generar_plan(perfil())


@pytest.mark.parametrize(
    "excepcion, texto",
    [
        (error_http(AuthenticationError, 401), "autenticación"),
        (error_http(RateLimitError, 429), "límite"),
        (error_http(NotFoundError, 404), "no existe"),
        (APIConnectionError(request=httpx.Request("POST", "https://api.groq.com/x")), "conexión"),
    ],
)
def test_errores_del_proveedor_se_traducen(excepcion, texto):
    gen, _ = generador(excepcion)
    with pytest.raises(ErrorIA, match=texto) as info:
        gen.generar_plan(perfil())
    assert info.value.detalle  # el error real no se oculta


def test_extraer_json_sin_llaves_falla():
    with pytest.raises(ValueError):
        extraer_json("sin json")
