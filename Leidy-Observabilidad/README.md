# Biblioteca distribuida con Elastic Observability — Leidy Saraguro

Dos servicios FastAPI se comunican por HTTP: **préstamos** consulta a **catálogo**. Ambos envían logs, métricas y trazas a Elastic Observability local, compuesto por Elasticsearch, Kibana y APM Server. No requiere cuenta ni claves.

## Ejecutar

Necesitas Docker Desktop con motor Linux, Docker Compose v2, Internet para la primera descarga, al menos 4 GB de memoria disponibles para Docker y los puertos `8011`, `8012`, `5601`, `8200` y `9200` libres. Desde esta carpeta:

```powershell
docker compose up --build -d
```

La primera descarga y el arranque de Elasticsearch/Kibana pueden tardar unos minutos. Compose ejecuta automáticamente el contenedor `demo`, que espera a APM Server y prueba éxito, latencia y excepción. Comprueba:

```powershell
docker compose logs demo
docker compose ps -a
```

`demo` debe terminar con código 0 y mostrar respuestas **200, 200 y 502**. Para repetir la prueba: `docker compose run --rm demo`.

| Componente | URL |
|---|---|
| Préstamos | http://localhost:8011/docs |
| Catálogo | http://localhost:8012/docs |
| Kibana | http://localhost:5601 |

## Qué demuestra

- `ok`: préstamo aprobado, logs `INFO` y traza entre los dos servicios.
- `slow`: consulta al catálogo con unos 2 segundos de retraso, logs `WARNING` y mayor duración.
- `error`: excepción simulada en catálogo, HTTP 502 en préstamos y logs `ERROR`.
- Los logs son JSON e incluyen `loan_id`, `book_id`, `reader_id`, `scenario`, `trace_id` y `span_id` cuando corresponden.
- Las métricas son `library_operations_total` y `library_operation_duration_ms`, con etiquetas de escenario y resultado.
- OpenTelemetry envía las tres señales por OTLP/HTTP a APM Server; `traceparent` enlaza la llamada entre préstamos y catálogo.

## Visualizar y analizar

Espera unos 10 segundos después de `demo` y abre **http://localhost:5601**. En Kibana, entra en **Observability > APM** para buscar `leidy-loans` y `leidy-catalog` y abrir una traza. En **Discover**, crea una vista de datos `logs-*` para revisar niveles y contexto, y otra `metrics-*` para buscar `library_operations_total` y `library_operation_duration_ms`. Compara `scenario=slow` con `ok`: la traza y la métrica señalan la latencia en catálogo; `error` aparece en los logs y la traza. También puedes revisar el JSON con `docker compose logs loans catalog`.

## Capturas para entregar

Guarda capturas **reales** en `screenshots/` con estos nombres:

- `01-compose.png`: `docker compose ps -a`, con `demo` terminado correctamente.
- `02-logs.png`: Kibana Discover con `INFO`, `WARNING`, `ERROR` y contexto.
- `03-traza.png`: Kibana APM con ambos servicios en una traza.
- `04-metricas.png`: Kibana Discover con operaciones y duración.

![Contenedores y prueba](screenshots/01-compose.png)

![Logs estructurados](screenshots/02-logs.png)

![Traza distribuida](screenshots/03-traza.png)

![Métricas](screenshots/04-metricas.png)

Para detener: `docker compose down`.

## Fuentes oficiales

- [Elastic: APM Server recibe OTLP logs, métricas y trazas](https://www.elastic.co/docs/solutions/observability/apm/opentelemetry-intake-api)
- [Elastic: instalación local con Docker](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/local-development-installation-quickstart)
- [OpenTelemetry: propagación de contexto](https://opentelemetry.io/docs/concepts/context-propagation/)"# SARAGURO_TALLER_OBSERVABILIDAD" 
