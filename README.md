# Disponibilidad de tiendas: dashboard + chatbot

Dashboard de la métrica `synthetic_monitoring_visible_stores` (1 al 11 de febrero de 2026) y un chatbot que responde preguntas sobre esos datos.

## Qué encontré en los datos
- 201 CSV en formato ancho (una columna cada 10 s). Unificados: 67.141 puntos, 1.987 duplicados sin conflictos.
- Es **una sola serie agregada**: no hay tiendas individuales, ciudades ni causas. El dashboard y el chatbot no las inventan.
- Ciclo diario claro y 2 caídas anómalas; la mayor, el **10 de febrero de 15:26 a 16:39 (hasta −70,9 %)**.

## Datos
El CSV no se publica en este repositorio. Para regenerar `data/availability.csv.gz` con el archivo de la prueba: `python prepare_data.py Archivo.zip` (hazlo antes de correr la app o las pruebas).

## Herramientas de IA
Claude Code (Claude Sonnet 5.6) para explorar los datos y escribir la mayor parte del código y las pruebas. Gemini (3.5 Flash-Lite, con 3.8 Flash de respaldo) dentro del chatbot.

## Arquitectura
`CSV -> prepare_data.py -> data/availability.csv.gz -> data.py (cálculos) -> FastAPI -> HTML + Chart.js`

Chatbot: la IA (Gemini) convierte la pregunta en una consulta validada, **el código calcula** y la IA redacta. Si la IA falla, hay respaldo por reglas. Cada respuesta muestra su cálculo.

## Decisiones
| Decisión | Por qué | En producción |
|---|---|---|
| Datos en un archivo, sin base de datos | 67 mil puntos caben en memoria | Base de series de tiempo |
| La IA no calcula ni ejecuta código | Evita cifras inventadas e inyección | Igual, con más operaciones |
| Incidente: <80 % de lo esperado por 5 min | Explicable; "esperado" = mediana de otros días ajustada al nivel del día | Umbrales calibrados y alertas |
| HTML sin framework | Menos piezas en 2 horas | Componentes |

## Correr
```
pip install -r requirements.txt
copiar .env.example como .env y poner GEMINI_API_KEY
uvicorn main:app --reload
```
Pruebas: `pip install -r requirements-dev.txt && pytest -q`. Evaluación del chatbot: `python evaluate.py`.

## Limitaciones
- Respuestas del chatbot de 7 a 17 s con la capa gratuita de Gemini, que a veces devuelve 503.
- El chatbot cubre 5 tipos de consulta.
- Sin autenticación ni límite de peticiones.
- Con 11 días, la línea base de "lo esperado" no separa bien por día de la semana.
- La magnitud de la métrica (millones) no parece un número de tiendas únicas; podría sumar varias observaciones del monitoreo por tienda (hipótesis sin confirmar). Habría que validar su definición con el equipo dueño.
