"""Integración con la API de IA (Groq).

Este es el único archivo que se comunica con el servicio de IA:
    perfil del usuario -> mensajes -> Groq -> texto JSON -> validación -> PlanEntrenamiento
"""

import json
import os
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv
from groq import (
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    Groq,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
)

from schemas import PROMPT_SISTEMA, PerfilUsuario, PlanEntrenamiento

MODELO = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
MAX_INTENTOS = 3
# En los modelos gpt-oss los tokens de razonamiento cuentan dentro de este límite.
MAX_TOKENS = 6000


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
    """Lee la clave desde .env o el entorno. Nunca está escrita en el código."""
    load_dotenv()
    return os.getenv("GROQ_API_KEY") or os.getenv("API_KEY")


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


class GeneradorPlanes:
    def __init__(self, api_key: str, cliente=None, modelo: str = MODELO):
        # `cliente` permite inyectar uno falso en las pruebas automáticas.
        self.cliente = cliente or Groq(api_key=api_key, timeout=90)
        self.modelo = modelo

    def generar_plan(self, perfil: PerfilUsuario) -> ResultadoIA:
        prompt_usuario = construir_prompt_usuario(perfil)
        mensajes = [
            {"role": "system", "content": PROMPT_SISTEMA},
            {"role": "user", "content": prompt_usuario},
        ]
        ultimo_error = ""

        for intento in range(1, MAX_INTENTOS + 1):
            eleccion = self._llamar(mensajes).choices[0]
            contenido = (eleccion.message.content or "").strip()

            if eleccion.finish_reason == "length":
                raise ErrorIA(
                    "La respuesta de la IA se cortó por ser demasiado larga. "
                    "Prueba con menos días por semana o menos minutos por sesión."
                )

            try:
                plan = PlanEntrenamiento.model_validate(extraer_json(contenido))
                return ResultadoIA(plan, prompt_usuario, contenido, intento)
            except ValueError as e:  # incluye JSONDecodeError y ValidationError
                ultimo_error = str(e)[:600]
                # Se le muestra su propio error al modelo para que corrija el formato.
                mensajes += [
                    {"role": "assistant", "content": contenido or "(respuesta vacía)"},
                    {
                        "role": "user",
                        "content": f"Tu respuesta no cumple el formato: {ultimo_error}\n"
                        "Devuelve solo el JSON corregido.",
                    },
                ]

        raise ErrorIA(
            f"La IA no devolvió un JSON válido después de {MAX_INTENTOS} intentos.",
            detalle=ultimo_error,
        )

    def _llamar(self, mensajes: list):
        """Una llamada a la API. Traduce los errores del proveedor a mensajes claros."""
        try:
            return self.cliente.chat.completions.create(
                model=self.modelo,
                messages=mensajes,
                temperature=0.3,
                max_completion_tokens=MAX_TOKENS,
                reasoning_effort="low",
            )
        except AuthenticationError as e:
            raise ErrorIA(
                "La clave API fue rechazada (error de autenticación). "
                "Revisa GROQ_API_KEY en tu archivo .env.",
                str(e),
            ) from e
        except RateLimitError as e:
            raise ErrorIA(
                "Se alcanzó el límite de uso o la cuota de la API. Espera un momento "
                "o revisa tu cuenta del proveedor.",
                str(e),
            ) from e
        except (NotFoundError, PermissionDeniedError) as e:
            raise ErrorIA(
                f"El modelo «{self.modelo}» no existe o tu cuenta no tiene acceso. "
                "Cambia GROQ_MODEL en .env por un modelo disponible.",
                str(e),
            ) from e
        except APIConnectionError as e:
            raise ErrorIA(
                "No se pudo conectar con Groq. Revisa tu conexión a Internet.",
                str(e),
            ) from e
        except APIStatusError as e:
            raise ErrorIA(f"Groq respondió con el error {e.status_code}.", str(e)) from e
