# AI Projects and Architectures

## Enterprise Agent Architectures

Design and implementation of AI systems based on multi-agent workflows using LangGraph.

Capabilities include:
- Task orchestration
- Tool execution
- API integrations
- Context management
- Stateful agent memory

---

## Retrieval-Augmented Generation (RAG)

Experience designing RAG systems for enterprise use cases:
- Vector-based retrieval
- Context injection into LLM prompts
- Persistent memory storage using Redis and MongoDB
- Structured knowledge base design
- Controlled response generation to reduce hallucinations

---

## Business Process Automation

Development of AI-driven systems capable of:
- Automating internal workflows
- Integrating with databases and corporate APIs
- Supporting decision-making processes
- Reducing manual operational overhead

Documented professional cases of Jonathan in this area: utility bill digitization, invoice email classification, and an internal assistant for queries and actions.
Casos profesionales documentados de Jonathan en esta área: digitización de facturas de servicios públicos, clasificación de correos con facturas y asistente interno para consultas y acciones.

---

## Utility Bill Digitization / Digitización de facturas de servicios públicos

Professional case of Jonathan, built together with his team.
- Before: bills from hundreds of utility providers, each with different labels and layouts, were entered by hand.
- Solution: a workflow of agents that extracts and validates the data from bills in different formats. Only uncertain fields are sent to human review.
- Accuracy: 99% of the fields saved automatically were correct. This figure refers to automatically saved fields, not to complete bills.
- Cost: USD 0.001 per bill on average.
- Client names are not documented in the portfolio.

Caso profesional de Jonathan, construido en equipo.
- Antes: las facturas de cientos de prestadores de servicios públicos, cada uno con etiquetas y formatos distintos, se transcribían a mano.
- Solución: un flujo de agentes que extrae y valida los datos de facturas con formatos distintos. Solo los campos dudosos pasan a revisión humana.
- Acierto: el 99 % de los campos guardados automáticamente fue correcto. La cifra se refiere a campos guardados automáticamente, no a facturas completas.
- Costo: USD 0,001 por factura en promedio.
- Los nombres de los clientes no están documentados en el portafolio.

---

## Invoice Email Classification / Clasificación de correos con facturas

Professional case of Jonathan.
- Before: a person reviewed every email by hand to identify the ones that contained invoices.
- Solution: a workflow that decides whether an email contains an invoice and leaves the doubtful cases for human review. Now a person only reviews the ambiguous emails.
- Delivery: Jonathan learned LangGraph as he went and delivered the first version of the classifier, written in TypeScript, in one month.
- No accuracy, volume, cost or client figures are documented for this case.

Caso profesional de Jonathan.
- Antes: una persona revisaba cada correo a mano para identificar los que contenían facturas.
- Solución: un flujo que distingue si un correo contiene una factura y deja los casos dudosos para revisión humana. Ahora una persona solo revisa los correos ambiguos.
- Entrega: Jonathan aprendió LangGraph sobre la marcha y entregó la primera versión del clasificador, escrita en TypeScript, en un mes.
- No hay cifras de precisión, volumen, costo ni clientes documentadas para este caso.

---

## Internal Assistant for Queries and Actions / Asistente interno para consultas y acciones

Professional case of Jonathan, built together with his team.
- Before: staff had to query databases, search documents and write emails in separate tools.
- Solution: an assistant that brings these tasks into one conversation. Depending on the request, it runs SQL queries, searches documents or sends emails.
- No metrics, client names or additional capabilities are documented for this case.

Caso profesional de Jonathan, construido en equipo.
- Antes: para responder a una solicitud había que consultar bases de datos, buscar documentos y redactar correos en herramientas separadas.
- Solución: un asistente que reúne esas tareas en una conversación. Según lo que se le pida, ejecuta consultas SQL, busca en documentos o envía correos.
- No hay métricas, nombres de clientes ni capacidades adicionales documentadas para este caso.
