# Spec: calidad y evaluación del chatbot

## Objetivo
Medir dónde falla el chatbot del portafolio antes de ajustar sus respuestas. Una respuesta correcta usa hechos respaldados por el perfil correcto, distingue a Jonathan de Pablo y reconoce cuándo no dispone de información. La primera entrega implementable es una línea base; esta PR solo documenta el plan.

## Comportamiento actual
`POST /chat` recibe `message` y `scope` (global, jonathan o pablo), mantiene historial y responde con eventos NDJSON `token` y `done`. LangGraph clasifica la consulta; la ruta de dominio recupera contexto vectorial por perfil y genera la respuesta. Contacto y consultas fuera de tema usan rutas aparte. Mantener el contrato HTTP y no probar en producción.

## Fase 1: línea base reproducible

1. Preparar 20 casos con hechos públicos o sintéticos: 4 de Jonathan, 4 de Pablo, 4 de atribución o ambigüedad (incluido el perfil global), 4 sin evidencia o fuera de tema y 4 paráfrasis en español e inglés, incluida una en varios turnos. Cada caso declara el historial si aplica, perfil, ruta esperada, evidencia, hechos requeridos o prohibidos y conducta si falta información. No exigir coincidencia de texto literal.
2. Probar por separado clasificación, recuperación y generación. Verificar la ruta esperada, el documento y perfil recuperados, y que la respuesta con fragmentos fijos no invente ni mezcle hechos. Probar el endpoint con dependencias simuladas: status, eventos NDJSON y evento final. Mantener el flujo de contacto y los límites existentes.
3. Publicar resultados por caso y categoría. Distinguir el primer fallo: clasificación, recuperación, generación o contrato HTTP. Medir si recupera la evidencia esperada, cubre los hechos, atribuye bien y se abstiene cuando corresponde. Una corrida real, si se autoriza por separado, registra revisión del conjunto, modelo, configuración y fecha; no guarda consultas de visitantes ni secretos.
4. Documentar un comando para repetir la suite. La ejecución por defecto debe usar fixtures locales y servicios simulados: sin credenciales, llamadas pagadas ni base de producción.

## Fase 2: mejoras guiadas por evidencia

Corregir solo fallos reproducibles. Si se recupera información del otro perfil, ajustar el alcance de búsqueda; si la evidencia es correcta pero la respuesta inventa, ajustar generación y abstención; si falla la ruta, corregir clasificación. Agregar una regresión por fallo. Comparar antes y después con los mismos casos y un conjunto adicional que no se haya usado para ajustar el sistema.

Criterios de aceptación: cero cruces de perfil y hechos sin respaldo en los casos críticos; ante ambigüedad no resuelta, pedir precisión o reconocer el límite. Mantener el contrato del stream, las cuotas y el flujo de contacto. Fijar metas porcentuales después de la línea base, no antes.

## Fuera de alcance

Frontend, demo de dígitos, migración de proveedores o bases, cambios de credenciales, despliegue y merge. Esta PR no incluye cambios de código.
