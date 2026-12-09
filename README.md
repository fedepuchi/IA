# Generador de Planes de Entrenamiento IA

| | |
|---|---|
| **Estudiante** | Federico Gismondi |
| **Asignatura** | Inteligencia Artificial — Universidad Interamericana de Panamá, III Cuatrimestre 2026 |
| **Docente** | Christopher A. Campusano S. |
| **Actividad** | Taller: Integración Práctica de Inteligencia Artificial (individual) |
| **Aplicación** | Generador de Planes de Entrenamiento IA |
| **Repositorio** | <https://github.com/fedepuchi/IA> |

## Objetivo

Aplicación web local que recibe el perfil de una persona (altura, peso, edad, experiencia, días disponibles,
minutos por sesión, objetivo y lesiones) y, mediante una **llamada programática a la API de Gemini (Google)**, obtiene un plan
semanal de entrenamiento en formato JSON. La aplicación valida esa respuesta y la muestra en pantalla.

**Por qué IA y no solo programación convencional:** un programa tradicional podría calcular el IMC o filtrar
ejercicios con reglas fijas (el IMC aquí se calcula con Python). Pero redactar un plan coherente que combine
objetivo en lenguaje libre, nivel, tiempo y lesiones requiere interpretar texto natural; eso lo hace el modelo.

## Herramientas utilizadas

| Herramienta | Uso |
|---|---|
| Python 3.11+ | Lenguaje principal |
| Streamlit | Interfaz web local |
| SDK `google-genai` | Comunicación con la API de IA |
| Modelo `gemini-3.6-flash` (configurable con `GEMINI_MODEL`) | Genera el plan |
| Pydantic | Valida la entrada del usuario y la salida de la IA |
| python-dotenv | Lee la clave API desde `.env` |
| pytest | Pruebas automáticas (sin gastar la API) |

> **Proveedor:** la guía usa OpenAI como ejemplo; este trabajo usa **Gemini (Google AI Studio)**, un proveedor
> alternativo con integración programática real (llamada a la API desde el código de la aplicación).

## Instrucciones para ejecutar

1. Crear y activar el entorno virtual:
   - macOS/Linux: `python3 -m venv .venv && source .venv/bin/activate`
   - Windows: `python -m venv .venv` y luego `.venv\Scripts\activate`
2. Instalar dependencias: `pip install -r requirements.txt`
3. Crear el archivo `.env` (copiando `.env.example`) y colocar tu clave personal de Gemini
   (se crea en <https://aistudio.google.com/apikey>):
   ```
   GEMINI_API_KEY=tu_clave_aqui
   ```
4. Ejecutar: `streamlit run app.py`
5. (Opcional) Pruebas automáticas: `pip install pytest` y luego `python -m pytest`

## Flujo de la integración

![Diagrama de arquitectura](diagrama_arquitectura.png)

```
Usuario → Formulario Streamlit (app.py) → Validación Pydantic (schemas.py)
        → Cliente Gemini (api.py) → API de Gemini / modelo → JSON
        → Validación del JSON (api.py) → Pantalla (app.py) → Usuario
```

| Etapa | Dónde ocurre |
|---|---|
| 1. El usuario llena el formulario | `app.py` (`st.form`) |
| 2. Se valida la entrada (objetivo vacío, rangos) | `schemas.PerfilUsuario` y `app.py` |
| 3. Se arma el mensaje con los datos del usuario | `api.construir_prompt_usuario` |
| 4. **Llamada a la IA** | `api.GeneradorPlanes._llamar` → `client.chat.completions.create(...)` |
| 5. El modelo responde con un JSON | Servidores de Google (Gemini) |
| 6. Se extrae y valida el JSON; si es inválido se le pide corregirlo (máx. 3 intentos) | `api.GeneradorPlanes.generar_plan` |
| 7. Se muestra el plan | `app.py` (`mostrar_resultado`) |

**Qué sale hacia la IA:** las instrucciones del sistema (`schemas.PROMPT_SISTEMA`) y el perfil escrito por el usuario.
**Qué regresa:** un objeto JSON con resumen, sesiones, ejercicios y recomendaciones. En la propia app,
el desplegable «Ver qué se envió a la IA y qué respondió» muestra ambos textos.

## Estructura del proyecto

```
app.py              Interfaz Streamlit
api.py              Integración con la API de IA y manejo de errores
schemas.py          Modelos de datos y prompt del sistema
tests/              Pruebas automáticas (cliente de IA simulado)
evidencias/         Pruebas realizadas con capturas
diagrama_arquitectura.png / .svg
requirements.txt  .env.example  .gitignore
```

## Manejo de errores

- Objetivo vacío o muy corto, o valores fuera de rango: aviso al usuario y **no se llama a la API**.
- Clave ausente, clave inválida, cuota/límite, modelo inexistente, falta de conexión y otros errores HTTP:
  mensaje claro en pantalla más un «Detalle técnico» con el error real del proveedor.
- Respuesta de la IA que no es JSON válido o no cumple el esquema: hasta 3 intentos, mostrando al modelo su error.
- Respuesta cortada por límite de tokens: se informa y se sugiere reducir días o minutos.

## Pruebas

Las tres pruebas manuales con capturas están en [`evidencias/PRUEBAS.md`](evidencias/PRUEBAS.md).
Además hay 24 pruebas automáticas en `tests/` que verifican el flujo completo con un cliente de IA simulado.

## Limitaciones conocidas

- El plan lo genera un modelo de lenguaje: puede ser impreciso, inconsistente entre ejecuciones o ignorar una
  instrucción (por ejemplo, devolver un número de sesiones distinto al pedido; la app lo avisa).
- **No es consejo médico.** No sustituye a un entrenador ni a un profesional de salud, y no verifica lesiones.
- Los textos libres (objetivo, limitaciones) se envían al modelo; se le indica que los trate como datos, pero
  ninguna instrucción en el prompt garantiza al 100 % la resistencia a la inyección de prompts.
- El tiempo total de los ejercicios puede no coincidir con los minutos por sesión que declara la IA (se observó en las pruebas).
- Gemini puede responder con errores de saturación o tiempo agotado (se observó un 504 en una consulta larga); la app lo informa.
  Se usa `thinking_level="low"` para que las respuestas tarden unos 10 segundos.
- Requiere Internet y una cuenta de Google AI Studio con acceso al modelo; está sujeta a los límites de uso del proveedor.
- Las pruebas automáticas no llaman a la API real, así que no detectan cambios en el comportamiento del modelo.

## Seguridad de credenciales

La clave API se lee solo desde `.env` (ignorado por Git) o variables de entorno (lo escrito en `.env` tiene prioridad). No está en el código, en las
capturas ni en el repositorio. Si se llegara a exponer, hay que revocarla en la consola del proveedor y crear otra.
