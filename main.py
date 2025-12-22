from groq import BaseModel
from api import GroqResponse
from schemas import AGENT_PROMPT, clienteModel, planModel, schema_json
from dotenv import load_dotenv
import os

load_dotenv()

API_KEY = os.getenv("API_KEY")

cliente = clienteModel(
    altura=180,
    peso=75,
    edad=28,
    genero="masculino"
)
query_data = f"""
Datos del usuario:
- Altura: {cliente.altura} cm
- Peso: {cliente.peso} kg
- Edad: {cliente.edad} años
- Género: {cliente.genero}

Genera un plan semanal de ejercicio y nutrición.
"""
Fitness = {
    "nivel_condicion": "MEDIO",
    "observaciones": "Buen estado físico general, sin lesiones previas.",
    "riesgos_detectados": []
}
Nutricion = {
    "calorias_objetivo": 2500,
    "alimentos_recomendados": [],
    "alimentos_a_evitar": [],
    "plan": None
}

medicalcondicion = {
    "limitaciones_entrenamiento": "Ninguna"
}

Input_ejerciciso = {
    "nivel_condicion": Fitness["nivel_condicion"],
    "observaciones": Fitness["observaciones"],
    "riesgos_detectados": Fitness["riesgos_detectados"],
    "calorias_objetivo": Nutricion["calorias_objetivo"],
    "alimentos_recomendados": Nutricion["alimentos_recomendados"],
    "alimentos_a_evitar": Nutricion["alimentos_a_evitar"],
    "plan": Nutricion["plan"],
    "limitaciones_entrenamiento": medicalcondicion["limitaciones_entrenamiento"],
    "Altura": cliente.altura,
    "Peso": cliente.peso,
    "edad": cliente.edad,
    "genero": cliente.genero
}
config = {
    "model": "openai/gpt-oss-120b",
    "temperature": 0.05,
    "max_tokens": 1500,
    "reasoning_effort": "medium"
}

class EjercicioInputModel(BaseModel):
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

OutputSchema = planModel
test_cliente = cliente
validacion = EjercicioInputModel(**Input_ejerciciso)
test = GroqResponse(API_KEY).structured_output_response(config,OutputSchema,AGENT_PROMPT, user_prompt=query_data)
print(test)

for chunk in test:
    if chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="")