# Pruebas del taller

Pruebas ejecutadas el 8 de diciembre de 2026 contra la API real de Gemini (modelo `gemini-3.6-flash`)
con la aplicación corriendo localmente (`streamlit run app.py`). La IA genera texto distinto en cada ejecución:
lo que se evalúa es que la respuesta cumpla lo pedido, no que sea idéntica.

| Prueba | Entrada | Resultado esperado | Resultado observado / comentario | Captura |
|---|---|---|---|---|
| 1 | Altura 170 cm, 70 kg, 25 años, masculino, principiante, 3 días, 45 min. Objetivo: «Bajar de peso y mejorar mi resistencia para correr 5 km». Sin limitaciones. | Plan con **3 sesiones**, ejercicios adecuados para principiante e IMC 24.2 mostrado. | **Cumplió.** La IA respondió en ~8 s, con JSON válido en el primer intento. Devolvió 3 sesiones (intervalos de carrera y fuerza base; carrera continua suave y movilidad; fuerza de piernas y trote), con caminata-trote y ejercicios de peso corporal, apropiados para principiante. El IMC (24.2) lo calculó Python y se muestra aparte. Incluye recomendaciones de seguridad y el aviso de que no sustituye a un profesional. **Observación:** cada sesión dice «45 minutos», pero la suma de los ejercicios no siempre coincide (la sesión 2 suma 35 min: 300 + 1200 + 600 s). | `prueba1_principiante.png` (y `prueba1_prompt_y_respuesta.png`: lo enviado y lo recibido) |
| 2 | Altura 160 cm, 62 kg, 40 años, femenino, intermedio, 4 días, 60 min. Objetivo: «Ganar fuerza en piernas y glúteos». Limitación: «Dolor leve en la rodilla derecha». | Plan con **4 sesiones**; los ejercicios evitan o adaptan lo que cargue la rodilla; incluye recomendaciones de seguridad. | **Cumplió, con matices.** Respondió en ~10 s y devolvió 4 sesiones (Día 1 a Día 4). Priorizó ejercicios de cadera y glúteo (hip thrust, peso muerto rumano con «flexión mínima de rodilla», pull-through, puente de glúteo unipodal), mencionó la rodilla derecha en las notas y en las recomendaciones («detener el ejercicio si el dolor aumenta»). **Observaciones:** (1) mantiene una «sentadilla a caja» en el día 3, que sigue cargando la rodilla aunque la adapta; (2) cada sesión de «60 minutos» tiene solo 3 ejercicios, que suman bastante menos tiempo real. Por eso el plan es informativo y no sustituye a un profesional. | `prueba2_con_limitacion.png` |
| 3 (entrada inválida) | Dejar «Objetivo principal» **vacío** y presionar «Generar plan con IA». | Aviso «Debes escribir tu objetivo principal…». **No** se llama a la API y la app no se rompe. | **Cumplió.** El aviso amarillo apareció al instante y la aplicación siguió funcionando. No se llama a la API: la validación ocurre antes (también lo comprueba la prueba automática `test_entrada_vacia_muestra_aviso_y_no_llama_a_la_ia`). | `prueba3_entrada_vacia.png` |

## Errores reales observados durante el desarrollo

| Situación | Qué hizo la aplicación |
|---|---|
| Clave inválida en `.env` (antes de pegar la correcta) | Respondió en ~2 s con «La clave API fue rechazada (error de autenticación). Revisa GEMINI_API_KEY en tu archivo .env.» y un desplegable «Detalle técnico» con el error de Google. No se rompió. |
| Una consulta de 4 días con el razonamiento del modelo al nivel por defecto | Google devolvió `504 DEADLINE_EXCEEDED` a los 90 s. La app mostró «El servicio de Gemini falló o está saturado (error 504). Intenta de nuevo en unos minutos.» Se redujo el razonamiento (`thinking_level="low"`) y la misma consulta pasó a tardar ~11 s. |

## Pruebas extra recomendadas (para la defensa)

| Entrada | Qué demuestra |
|---|---|
| Objetivo sin relación con el ejercicio, p. ej. «Quiero una receta de pizza». | La IA devuelve cero sesiones y la app lo avisa en lugar de fallar. |
| Quitar o renombrar `.env` temporalmente y generar un plan. | Mensaje claro de «No se encontró GEMINI_API_KEY». |
| 7 días y 180 minutos por sesión. | Respuesta muy larga: se informa si se corta, o la app avisa si el número de sesiones no coincide. |

## Pruebas automáticas

`python -m pytest` ejecuta 24 pruebas con un cliente de IA simulado (no gasta la API). Cubren entrada vacía,
rangos inválidos, respuesta correcta, JSON con texto alrededor, JSON inválido con reintento, respuesta vacía,
respuesta cortada, respuesta bloqueada por filtros y los errores de autenticación, cuota, modelo inexistente,
servidor saturado y conexión, además de la interfaz (sin clave, error de la IA, sesión sin ejercicios).
