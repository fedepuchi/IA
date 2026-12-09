"""Generador de Planes de Entrenamiento con IA (interfaz Streamlit).

Flujo:  Usuario -> este formulario -> api.py -> API de Gemini -> JSON -> validación -> pantalla
Ejecutar con:  streamlit run app.py
"""

import pandas as pd
import streamlit as st
from pydantic import ValidationError

from api import ErrorIA, GeneradorPlanes, ResultadoIA, obtener_api_key
from schemas import PerfilUsuario

st.set_page_config(page_title="Generador de Planes de Entrenamiento IA", page_icon="🏋️")
st.title("🏋️ Generador de Planes de Entrenamiento IA")
st.write(
    "Completa tu perfil y la IA diseñará un plan semanal de entrenamiento "
    "adaptado a tu nivel, tu tiempo y tus limitaciones."
)

with st.expander("¿Cómo funciona?"):
    st.markdown(
        "1. Escribes tus datos en el formulario.\n"
        "2. **Python** valida los datos y calcula tu IMC.\n"
        "3. La aplicación envía tu perfil y unas instrucciones a la **API de Gemini**.\n"
        "4. El modelo devuelve el plan en formato JSON.\n"
        "5. La aplicación valida ese JSON y lo muestra en pantalla.\n\n"
        "Tu clave API vive solo en el servidor (archivo `.env`), nunca en el navegador."
    )

with st.form("perfil"):
    c1, c2, c3 = st.columns(3)
    altura = c1.number_input("Altura (cm)", min_value=100, max_value=250, value=170)
    peso = c2.number_input("Peso (kg)", min_value=30.0, max_value=300.0, value=70.0, step=0.5)
    edad = c3.number_input("Edad", min_value=14, max_value=90, value=25)

    c4, c5 = st.columns(2)
    genero = c4.selectbox("Género", ["masculino", "femenino", "otro"])
    experiencia = c5.selectbox("Experiencia entrenando", ["principiante", "intermedio", "avanzado"])

    c6, c7 = st.columns(2)
    dias = c6.slider("Días de entrenamiento por semana", 1, 7, 3)
    minutos = c7.slider("Minutos por sesión", 15, 180, 45, step=5)

    objetivo = st.text_area(
        "Objetivo principal",
        placeholder="Ej.: bajar de peso y mejorar mi resistencia para correr 5 km",
        height=90,
    )
    limitaciones = st.text_area(
        "Lesiones o limitaciones (opcional)",
        placeholder="Ej.: dolor leve en la rodilla derecha",
        height=70,
    )
    enviar = st.form_submit_button("Generar plan con IA")


def mensajes_de_validacion(error: ValidationError) -> list[str]:
    """Convierte los errores de Pydantic en mensajes comprensibles."""
    mensajes = []
    for e in error.errors():
        campo = str(e["loc"][0]) if e["loc"] else "datos"
        if campo == "objetivo":
            mensajes.append("Debes escribir tu objetivo principal (mínimo 5 caracteres) antes de continuar.")
        else:
            mensajes.append(f"El valor de «{campo}» no es válido: {e['msg']}.")
    return mensajes


def mostrar_resultado(resultado: ResultadoIA, perfil: PerfilUsuario) -> None:
    plan = resultado.plan
    st.subheader("Tu plan semanal")
    st.caption(f"IMC calculado: {perfil.imc} (cálculo hecho por Python, no por la IA)")
    st.info(plan.resumen_general)

    if not plan.sesiones:
        st.warning("La IA no generó sesiones para esta solicitud. Revisa que el objetivo trate de ejercicio o bienestar.")
    elif len(plan.sesiones) != perfil.dias_por_semana:
        st.warning(
            f"Pediste {perfil.dias_por_semana} días, pero la IA devolvió {len(plan.sesiones)} sesiones. "
            "Los modelos de IA pueden equivocarse: revisa el plan."
        )

    for i, sesion in enumerate(plan.sesiones):
        titulo = (
            f"{sesion.nombre_sesion} · {sesion.tipo_entrenamiento} · "
            f"{sesion.duracion_total_aproximada} · intensidad {sesion.intensidad_sesion}"
        )
        with st.expander(titulo, expanded=(i == 0)):
            if not sesion.ejercicios:
                st.caption("La IA no incluyó ejercicios en esta sesión.")
                continue
            filas = [
                {
                    "Ejercicio": e.nombre,
                    "Series": e.series,
                    "Repeticiones": e.repeticiones,
                    "Duración (s)": e.duracion_segundos,
                    "Descanso (s)": e.descanso_segundos,
                    "Intensidad": e.intensidad,
                    "Notas": e.observaciones or e.descripcion or "",
                }
                for e in sesion.ejercicios
            ]
            # st.table ajusta el texto largo de Notas (st.dataframe lo cortaba)
            st.table(pd.DataFrame(filas).set_index("Ejercicio"))

    if plan.recomendaciones_seguridad:
        st.markdown("**Recomendaciones de seguridad**")
        for r in plan.recomendaciones_seguridad:
            st.markdown(f"- {r}")

    st.caption(
        "⚠️ Plan generado por IA con fines informativos. No sustituye la opinión de un médico "
        "ni de un entrenador profesional; consulta a uno si tienes dudas o condiciones de salud."
    )

    with st.expander("Ver qué se envió a la IA y qué respondió"):
        st.markdown("**Enviado a la IA (mensaje de usuario):**")
        st.code(resultado.prompt_usuario, language="text")
        st.markdown(f"**Respuesta de la IA** (intentos usados: {resultado.intentos}):")
        st.code(resultado.respuesta_cruda, language="json")


if enviar:
    st.session_state.pop("resultado", None)
    try:
        perfil = PerfilUsuario(
            altura_cm=altura,
            peso_kg=peso,
            edad=edad,
            genero=genero,
            experiencia=experiencia,
            dias_por_semana=dias,
            minutos_por_sesion=minutos,
            objetivo=objetivo,
            limitaciones=limitaciones,
        )
    except ValidationError as e:
        for mensaje in mensajes_de_validacion(e):
            st.warning(mensaje)
    else:
        api_key = obtener_api_key()
        if not api_key:
            st.error("No se encontró GEMINI_API_KEY en el archivo .env. Consulta el README para crearlo.")
        else:
            try:
                with st.spinner("La IA está diseñando tu plan..."):
                    resultado = GeneradorPlanes(api_key).generar_plan(perfil)
                st.session_state["resultado"] = (resultado, perfil)
            except ErrorIA as e:
                st.error(f"No fue posible completar la solicitud: {e}")
                if e.detalle:
                    with st.expander("Detalle técnico del error"):
                        st.code(e.detalle)
            except Exception as e:  # último recurso: mostrar el error real, no ocultarlo
                st.error(f"Error inesperado ({type(e).__name__}): {e}")

# El resultado se guarda en session_state para que sobreviva a los reruns de Streamlit.
if "resultado" in st.session_state:
    mostrar_resultado(*st.session_state["resultado"])
