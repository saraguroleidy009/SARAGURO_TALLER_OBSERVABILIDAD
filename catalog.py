import asyncio
import time
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from opentelemetry import propagate
from opentelemetry.trace import SpanKind, Status, StatusCode

from observability import logger, record_operation, trace_id, tracer

app = FastAPI(title="Catálogo de Leidy")


@app.get("/health")
def health():
    return {"status": "ok", "service": "catalog"}


@app.get("/books/{book_id}/availability")
async def check_book(
    book_id: str,
    request: Request,
    scenario: Literal["ok", "slow", "error"] = "ok",
):
    started = time.perf_counter()
    outcome = "error"
    parent = propagate.extract(dict(request.headers))
    with tracer.start_as_current_span(
        "check_book", context=parent, kind=SpanKind.SERVER
    ) as span:
        span.set_attribute("book.id", book_id)
        span.set_attribute("demo.scenario", scenario)
        logger.info(
            "Consulta de disponibilidad recibida",
            extra={"book_id": book_id, "scenario": scenario},
        )
        try:
            if scenario == "slow":
                await asyncio.sleep(2)
            if scenario == "error":
                raise RuntimeError("Base de catálogo simulada no disponible")
            outcome = "success"
            logger.info(
                "Libro disponible",
                extra={"book_id": book_id, "scenario": scenario},
            )
            return {"book_id": book_id, "available": True, "trace_id": trace_id()}
        except RuntimeError as exc:
            span.record_exception(exc)
            span.set_status(Status(StatusCode.ERROR))
            logger.error(
                "Fallo al consultar el catálogo",
                extra={"book_id": book_id, "scenario": scenario, "error": str(exc)},
            )
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        finally:
            elapsed_ms = record_operation(started, scenario, outcome)
            if elapsed_ms >= 1500:
                logger.warning(
                    "Catálogo con latencia alta",
                    extra={"book_id": book_id, "scenario": scenario, "duration_ms": elapsed_ms},
                )
