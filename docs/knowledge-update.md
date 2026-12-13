# Actualizar la base de conocimiento sin re-embeber todo

El chatbot lee su conocimiento de la tabla `knowledge_base` de SQLite (`data/portfolio.db` en `render-deploy`; el `Dockerfile` la copia a la imagen). Cada fragmento es una sección `##` de `knowledge/<perfil>_knowledge/*.md`, con `source_id = <scope>/<archivo>/<slug-del-título>` y su propio embedding.

`python -m scripts.seed_knowledge` (sin opciones) re-embebe **todos** los fragmentos y borra los que ya no existen. Para cambios puntuales se usa el modo incremental.

## Qué hace `--changed-only`

- Compara el texto de cada sección con el guardado en la base.
- Embebe solo los fragmentos **nuevos** o **modificados**; el resto de vectores, scopes y prompts no se tocan.
- No borra nada (los fragmentos huérfanos se reportan como `stale (kept)`).
- Limitación: no detecta un cambio solo en el título `# ...` de un archivo (ese título se antepone al embedding). Para eso, usar la carga completa.
- Solo se envía a OpenRouter (`openai/text-embedding-3-small`) el texto público de los fragmentos cambiados.

## Procedimiento

1. Editar los `.md` de `knowledge/`. Para actualizar un tema existente, editar su sección; no duplicarla.
2. Trabajar sobre **una copia** de la base versionada. `git show` evita abrir el archivo de trabajo y no crea `-wal`/`-shm`:

   ```bash
   git show render-deploy:data/portfolio.db > /tmp/portfolio.copy.db
   ```

3. Ver el plan sin llamadas a la API (no necesita clave):

   ```bash
   cd $(mktemp -d)   # directorio vacío: evita que se cargue un .env por accidente
   PYTHONPATH=<repo> python -m scripts.seed_knowledge --changed-only --dry-run --db /tmp/portfolio.copy.db
   ```

   Debe listar solo los fragmentos que cambiaste. Si aparece algo más, el `.md` y la base ya estaban desalineados: revisar antes de continuar.

4. Generar los embeddings (la clave se pasa por entorno; no la imprimas ni la guardes en el repo):

   ```bash
   PYTHONPATH=<repo> OPENROUTER_API_KEY=... python -m scripts.seed_knowledge --changed-only --db /tmp/portfolio.copy.db
   ```

5. Verificar que solo cambiaron las filas esperadas (mismos `source_id`, `embedding` y `sections` en las demás) y que `prompts` quedó idéntica.
6. Probar con la copia: levantar el backend con `SQLITE_DB_PATH=/tmp/portfolio.copy.db` y ejecutar la suite de preguntas. No usar la base de producción para pruebas.
7. Tests sin red: desde un directorio vacío,
   `PYTHONPATH=<repo> python -m unittest discover -s <repo>/tests -t <repo>` (ver `tests/__init__.py`).

## Llevarlo a producción

Con Docker, la base viaja en la imagen: hay que reemplazar `data/portfolio.db` por la copia actualizada, commitear y desplegar. Si en Render `SQLITE_DB_PATH` apunta a un disco persistente, esa base **no** se actualiza con el commit: ejecutar allí el mismo comando `--changed-only` (con `--db` apuntando a ese archivo) o copiar la base actualizada. Los prompts no cambian con este procedimiento (se siembran aparte con `scripts.seed_prompts`).

## Caso: automatización de Jonathan (2026-12-13)

Cambios en `knowledge/jonathan_knowledge/05_projects_ai.md` (scope `jonathan`):

| Fragmento (`source_id` bajo `jonathan/05_projects_ai/`) | Estado |
|---|---|
| `business_process_automation` | modificado: referencia los tres casos |
| `utility_bill_digitization_digitizaci_n_de_facturas_de_servicios_p_blicos` | nuevo |
| `invoice_email_classification_clasificaci_n_de_correos_con_facturas` | nuevo |
| `internal_assistant_for_queries_and_actions_asistente_interno_para_consultas_y_acciones` | nuevo |

Cada caso está en español e inglés dentro del mismo fragmento. Las cifras documentadas: caso 1, 99 % de acierto en los campos guardados automáticamente (no en facturas completas) y USD 0,001 por factura en promedio; casos 2 y 3 no tienen métricas.
