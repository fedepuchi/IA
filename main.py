from pydantic import conint
from api import GroqResponse
from schemas import AGENT_PROMPT, clienteModel,TrainingPlanBuilderOutput 
from dotenv import load_dotenv
import os
import json
load_dotenv()

API_KEY = os.getenv("API_KEY")

def safe_parse_json(raw: str) -> dict:
    start = raw.find("{")
    end = raw.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object found")
    return json.loads(raw[start:end + 1])





cliente = clienteModel(
    nivel_condicion="medium",
    observaciones="Buen estado físico general, sin lesiones previas.",
    riesgos_detectados=[],
    calorias_objetivo=2500,
    alimentos_recomendados=[],
    alimentos_a_evitar=[],
    plan=None,
    limitaciones_entrenamiento=None,
    Altura=180,
    Peso=75,
    edad=28,
    genero="masculino",
    experiencia_entrenando="medium",
    dias_para_entrenar=3,
    lifestyle=None,
    goals=None
)

query_data = f"""
Datos del usuario:
- Altura: {cliente.Altura} cm
- Peso: {cliente.Peso} kg
- Edad: {cliente.edad} años
- Género: {cliente.genero}
Información adicional:
- Nivel de condición física: {cliente.nivel_condicion}  
- Observaciones: {cliente.observaciones}
- Riesgos detectados: {cliente.riesgos_detectados}
- Calorías objetivo diarias: {cliente.calorias_objetivo} kcal
- Alimentos recomendados: {cliente.alimentos_recomendados}
- Alimentos a evitar: {cliente.alimentos_a_evitar}
- Plan nutricional: {cliente.plan}
- Limitaciones para el entrenamiento: {cliente.limitaciones_entrenamiento}.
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



config = {
    "model": "openai/gpt-oss-120b",
    "temperature": 0,
    "max_tokens": 1500,
    "reasoning_effort": "medium"
}

OutputSchema = TrainingPlanBuilderOutput



test_cliente = cliente
validacion = clienteModel.model_validate(cliente)

clienteModel.model_validate(validacion)
MAX_RETRIES = 5

for attempt in range(MAX_RETRIES):
    test = GroqResponse(API_KEY).structured_output_response(
        config=config,
        OutputSchema=TrainingPlanBuilderOutput,
        AGENT_PROMPT=AGENT_PROMPT,
        user_prompt=query_data
    )

    raw = test.choices[0].message.content

    if raw and raw.strip():
        try:
            data = safe_parse_json(raw)
            plan = TrainingPlanBuilderOutput.model_validate(data)
            break
        except Exception as e:
            print(f"Retry {attempt+1}: invalid JSON")
    else:
        print(f"Retry {attempt+1}: empty response")
else:
    raise RuntimeError("LLM failed after retries")

TrainingPlanBuilderOutput.model_validate(data)

print(json.loads(test.choices[0].message.content))