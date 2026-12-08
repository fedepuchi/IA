# Pruebas del taller

Ejecuta la app con `streamlit run app.py`, haz cada prueba, toma una captura de pantalla
y guárdala en esta carpeta con el nombre indicado. Luego completa la columna «Resultado observado».
**No muestres la clave API en las capturas.**

| Prueba | Entrada | Resultado esperado | Resultado observado / comentario | Captura |
|---|---|---|---|---|
| 1 | Altura 170 cm, 70 kg, 25 años, masculino, principiante, 3 días, 45 min. Objetivo: «Bajar de peso y mejorar mi resistencia para correr 5 km». Sin limitaciones. | Plan con **3 sesiones**, ejercicios adecuados para principiante e IMC 24.2 mostrado. | _(completar después de ejecutarla)_ | `prueba1_principiante.png` |
| 2 | Altura 160 cm, 62 kg, 40 años, femenino, intermedio, 4 días, 60 min. Objetivo: «Ganar fuerza en piernas y glúteos». Limitación: «Dolor leve en la rodilla derecha». | Plan con **4 sesiones**; los ejercicios evitan o adaptan lo que cargue la rodilla; incluye recomendaciones de seguridad. | _(completar después de ejecutarla)_ | `prueba2_con_limitacion.png` |
| 3 (entrada inválida) | Dejar «Objetivo principal» **vacío** (o escribir solo espacios) y presionar «Generar plan con IA». | Aviso «Debes escribir tu objetivo principal…». **No** se llama a la API y la app no se rompe. | _(completar después de ejecutarla)_ | `prueba3_entrada_vacia.png` |

## Pruebas extra recomendadas (para la defensa)

| Entrada | Qué demuestra |
|---|---|
| Objetivo sin relación con el ejercicio, p. ej. «Quiero una receta de pizza». | La IA devuelve cero sesiones y la app lo avisa en lugar de fallar. |
| Quitar o renombrar `.env` temporalmente y generar un plan. | Mensaje claro de «No se encontró GEMINI_API_KEY». |
| Poner una clave incorrecta en `.env`. | Mensaje de autenticación + «Detalle técnico» con el error real. |
| 7 días y 180 minutos por sesión. | Respuesta muy larga: se informa si se corta, o la app avisa si el número de sesiones no coincide. |

## Pruebas automáticas

`python -m pytest` ejecuta 23 pruebas con un cliente de IA simulado (no gasta la API). Cubren entrada vacía,
rangos inválidos, respuesta correcta, JSON con texto alrededor, JSON inválido con reintento, respuesta vacía,
respuesta cortada y los errores de autenticación, cuota, modelo inexistente y conexión.
