"""Integración con la API de IA (Google Gemini).

Este es el único archivo que se comunica con el servicio de IA:
    perfil del usuario -> contenido -> Gemini -> texto JSON -> validación -> PlanEntrenamiento
"""

import json
import os
from dataclasses import dataclass
from typing import Optional

import httpx2  # dependencia de google-genai: sus errores de red/timeout
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

from schemas import PROMPT_SISTEMA, PerfilUsuario, PlanEntrenamiento

MODELO_PREDETERMINADO = "gemini-3.6-flash"
MAX_INTENTOS = 3
# En los modelos Gemini los tokens de razonamiento cuentan dentro de este límite.
MAX_TOKENS = 16000
TIMEOUT_MS = 90_000


class ErrorIA(Exception):
    """Error con un mensaje claro para el usuario. `detalle` guarda el error real."""

    def __init__(self, mensaje: str, detalle: Optional[str] = None):
        super().__init__(mensaje)
        self.detalle = detalle


@dataclass
class ResultadoIA:
    plan: PlanEntrenamiento
    prompt_usuario: str  # lo que SALIÓ de la aplicación hacia la IA
    respuesta_cruda: str  # lo que REGRESÓ de la IA, antes de validar
    intentos: int


def obtener_api_key() -> Optional[str]:
    """Lee la clave desde .env o el entorno. Nunca está escrita en el código.

    override=True: si editas .env mientras la app corre, el cambio se aplica sin reiniciar.
    """
    load_dotenv(override=True)
    return os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")


def construir_prompt_usuario(perfil: PerfilUsuario) -> str:
    return (
        "Perfil de la persona:\n"
        f"- Altura: {perfil.altura_cm} cm\n"
        f"- Peso: {perfil.peso_kg} kg (IMC calculado: {perfil.imc})\n"
        f"- Edad: {perfil.edad} años\n"
        f"- Género: {perfil.genero}\n"
        f"- Experiencia entrenando: {perfil.experiencia}\n"
        f"- Días disponibles por semana: {perfil.dias_por_semana}\n"
        f"- Minutos por sesión: {perfil.minutos_por_sesion}\n"
        f"- Objetivo (texto del usuario): {perfil.objetivo}\n"
        f"- Lesiones o limitaciones (texto del usuario): {perfil.limitaciones or 'Ninguna indicada'}\n"
    )


def extraer_json(texto: str) -> dict:
    """Toma el objeto JSON de la respuesta, aunque venga con texto alrededor."""
    inicio, fin = texto.find("{"), texto.rfind("}")
    if inicio == -1 or fin == -1 or fin < inicio:
        raise ValueError("la respuesta no contiene un objeto JSON")
    return json.loads(texto[inicio : fin + 1])


def _mensaje(rol: str, texto: str) -> dict:
    return {"role": rol, "parts": [{"text": texto}]}


class GeneradorPlanes:
    def __init__(self, api_key: str, cliente=None, modelo: Optional[str] = None):
        # `cliente` permite inyectar uno falso en las pruebas automáticas.
        self.cliente = cliente or genai.Client(
            api_key=api_key, http_options=types.HttpOptions(timeout=TIMEOUT_MS)
        )
        self.modelo = modelo or os.getenv("GEMINI_MODEL") or MODELO_PREDETERMINADO

    def generar_plan(self, perfil: PerfilUsuario) -> ResultadoIA:
        prompt_usuario = construir_prompt_usuario(perfil)
        contenidos = [_mensaje("user", prompt_usuario)]
        ultimo_error = ""

        for intento in range(1, MAX_INTENTOS + 1):
            respuesta = self._llamar(contenidos)
            candidatos = respuesta.candidates or []
            if not candidatos:
                bloqueo = getattr(respuesta.prompt_feedback, "block_reason", None)
                raise ErrorIA(
                    "Gemini no devolvió ninguna respuesta"
                    + (f" (solicitud bloqueada: {bloqueo})." if bloqueo else ".")
                )

            contenido = (respuesta.text or "").strip()
            motivo = candidatos[0].finish_reason

            if motivo == types.FinishReason.MAX_TOKENS:
                raise ErrorIA(
                    "La respuesta de la IA se cortó por ser demasiado larga. "
                    "Prueba con menos días por semana o menos minutos por sesión."
                )
            if not contenido and motivo not in (None, types.FinishReason.STOP):
                raise ErrorIA(f"Gemini detuvo la respuesta antes de terminar (motivo: {motivo.name}).")

            try:
                plan = PlanEntrenamiento.model_validate(extraer_json(contenido))
                return ResultadoIA(plan, prompt_usuario, contenido, intento)
            except ValueError as e:  # incluye JSONDecodeError y ValidationError
                ultimo_error = str(e)[:600]
                # Se le muestra su propio error al modelo para que corrija el formato.
                contenidos += [
                    _mensaje("model", contenido or "(respuesta vacía)"),
                    _mensaje(
                        "user",
                        f"Tu respuesta no cumple el formato: {ultimo_error}\n"
                        "Devuelve solo el JSON corregido.",
                    ),
                ]

        raise ErrorIA(
            f"La IA no devolvió un JSON válido después de {MAX_INTENTOS} intentos.",
            detalle=ultimo_error,
        )

    def _llamar(self, contenidos: list):
        """Una llamada a la API. Traduce los errores del proveedor a mensajes claros."""
        try:
            return self.cliente.models.generate_content(
                model=self.modelo,
                contents=contenidos,
                config=types.GenerateContentConfig(
                    system_instruction=PROMPT_SISTEMA,
                    response_mime_type="application/json",
                    temperature=0.3,
                    max_output_tokens=MAX_TOKENS,
                    # Menos razonamiento = respuestas mucho más rápidas. "low" lo aceptan
                    # gemini-3.5-flash-lite, gemini-3.6-flash y gemini-3.8-flash.
                    thinking_config=types.ThinkingConfig(thinking_level="low"),
                ),
            )
        except errors.ClientError as e:
            texto = f"{e.message or ''} {e.details or ''}"
            if e.code in (401, 403) or "API key" in texto or "API_KEY" in texto:
                raise ErrorIA(
                    "La clave API fue rechazada (error de autenticación). "
                    "Revisa GEMINI_API_KEY en tu archivo .env.",
                    str(e),
                ) from e
            if e.code == 429:
                raise ErrorIA(
                    "Se alcanzó el límite de uso o la cuota de la API. Espera un momento "
                    "o revisa tu cuenta de Google AI Studio.",
                    str(e),
                ) from e
            if e.code == 404:
                raise ErrorIA(
                    f"El modelo «{self.modelo}» no existe o tu cuenta no tiene acceso. "
                    "Cambia GEMINI_MODEL en .env por un modelo disponible.",
                    str(e),
                ) from e
            raise ErrorIA(f"Gemini rechazó la solicitud (error {e.code} {e.status}).", str(e)) from e
        except errors.ServerError as e:
            raise ErrorIA(
                f"El servicio de Gemini falló o está saturado (error {e.code}). "
                "Intenta de nuevo en unos minutos.",
                str(e),
            ) from e
        except httpx2.TransportError as e:  # sin conexión, DNS, timeout...
            raise ErrorIA(
                "No se pudo conectar con Gemini. Revisa tu conexión a Internet.",
                f"{type(e).__name__}: {e}",
            ) from e
