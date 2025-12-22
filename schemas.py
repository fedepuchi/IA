from pydantic import BaseModel, Field
from typing import Dict, List
from dataclasses import dataclass

altura: float = Field(...)
peso: float = Field(...)
edad: int = Field(...)
genero: str = Field(...)

AGENT_PROMPT = """
Eres un entrenador experto en desarrollo personal de ejercicio y bienestar.
Debes dar un plan de ejercicios personalizado a los usuarios, teniendo en cuenta
su peso, edad, género y altura.
Utiliza un lenguaje motivacional y positivo para animar a los usuarios a seguir el plan.

"""

Cliente = f"""
Datos del usuario:
- Altura: {{altura}} cm
- Peso: {{peso}} kg
- Edad: {{edad}} años
- Género: {{genero}}

"""
class clienteModel(BaseModel):
    altura: float
    peso: float
    edad: int
    genero: str

class planModel(BaseModel):
    intro: str
    ejercicios: List[str]



schema_json = {
    "type": "object",
    "properties": {
        "intro": {"type": "string"},
        "ejercicios": {
            "type": "array",
            "items": {"type": "string"}
        },    
    },
    "required": ["intro", "ejercicios", "nutricion"]
}