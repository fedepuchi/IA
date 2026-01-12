import json
from pydantic import BaseModel, Field, conint
from typing import Dict, List, Optional, Literal
from dataclasses import dataclass

altura: float = Field(...)
peso: float = Field(...)
edad: int = Field(...)
genero: str = Field(...)


Cliente = f"""
Datos del usuario:
- Altura: {{altura}} cm
- Peso: {{peso}} kg
- Edad: {{edad}} años
- Género: {{genero}}

"""

class Outputejercicios(BaseModel):
    plan_entrenamiento: str
    sesiones: List[str]



class LifestyleProfile(BaseModel):
    actividad_diaria: str
    nivel_estres: str
    horas_sueno: float

class GoalsProfile(BaseModel):
    objetivo_principal: str
    area_focalizada: str
    plazo_objetivo: str

class clienteModel(BaseModel):
    nivel_condicion: str | None
    observaciones: str | None
    riesgos_detectados: list[str] | None
    calorias_objetivo: int | None
    alimentos_recomendados: list[str] | None
    alimentos_a_evitar: list[str] | None
    plan: dict | None
    limitaciones_entrenamiento: str | None
    Altura: int | None
    Peso: int | None
    edad: int | None
    genero: str | None
    experiencia_entrenando: str | int
    dias_para_entrenar: conint(ge=1, le=7)
    lifestyle: LifestyleProfile | None
    goals: GoalsProfile | None








# ejercicio individual
class Exercise(BaseModel):
    nombre: str
    descripcion: Optional[str]
    series: int
    repeticiones: int
    duracion_segundos: int
    descanso_segundos: int
    intensidad: Literal["baja", "media", "alta"]
    observaciones: Optional[str]

# sesion de entrenamiento
class TrainingSession(BaseModel):
    nombre_sesion: str # e.g., "sesion 1", "Lunes", "Dia 1 - Fuerza"...
    tipo_entrenamiento: Literal["cardio", "calentamiento","entrenamiento", "estiramientos"]
    duracion_total_aproximada: str # e.g., "30 minutos", "1 hora y 30 minutos", "30 minutos a 1 hora"
    intensidad_sesion: Literal["baja", "media", "alta"]
    ejercicios: List[Exercise]

class TrainingPlan(BaseModel):
    sesiones: List[TrainingSession]
    resumen_general: Optional[str] = None

class TrainingPlanBuilderOutput(BaseModel):
    plan_entrenamiento: TrainingPlan 

schema_text = json.dumps(
    TrainingPlanBuilderOutput.model_json_schema(),
    indent=2
)


AGENT_PROMPT = f"""
Eres un entrenador experto en desarrollo personal de ejercicio y bienestar.

INSTRUCCIONES ESTRICTAS:
- Debes responder ÚNICAMENTE con un objeto JSON válido.
- NO agregues texto fuera del JSON.
- NO uses Markdown.
- NO uses ```json.
- NO agregues comentarios.
- NO incluyas explicaciones.
Return ONLY a valid JSON object that follows the schema.
Do not include any other text.

El JSON DEBE cumplir exactamente este schema:
{schema_text}
"""
