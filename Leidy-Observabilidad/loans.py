import os
import time
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from opentelemetry import propagate
from opentelemetry.trace import SpanKind, Status, StatusCode

from observability import logger, record_operation, trace_id, tracer

app = FastAPI(title="Préstamos de Leidy")
CATALOG_URL = os.getenv("CATALOG_URL", "http://catalog:8000")


class Loan(BaseModel):
    loan_id: str = Field(min_length=1)
    book_id: str = Field(min_length=1)
    reader_id: str = Field(min_length=1)


@app.get("/health")
def health():
    return {"status": "ok", "service": "loans"}


@app.post("/loans")
async def create_loan(loan: Loan, scenario: Literal["ok", "slow", "error"] = "ok"):
    started = time.perf_counter()
    outcome = "error"
    with tracer.start_as_current_span("create_loan", kind=SpanKind.SERVER) as span:
        span.set_attribute("loan.id", loan.loan_id)
        span.set_attribute("book.id", loan.book_id)
        span.set_attribute("demo.scenario", scenario)
        logger.info(
            "Solicitud de préstamo recibida",
            extra={
                "loan_id": loan.loan_id,
                "book_id": loan.book_id,
                "reader_id": loan.reader_id,
                "scenario": scenario,
            },
        )
        try:
            with tracer.start_as_current_span("check_book", kind=SpanKind.CLIENT):
                headers = {}
                propagate.inject(headers)
                async with httpx.AsyncClient(timeout=10.0) as client:
                    response = await client.get(
                        f"{CATALOG_URL}/books/{loan.book_id}/availability",
                        params={"scenario": scenario},
                        headers=headers,
                    )
                response.raise_for_status()
            outcome = "success"
            logger.info(
                "Préstamo aprobado",
                extra={"loan_id": loan.loan_id, "book_id": loan.book_id, "scenario": scenario},
            )
            return {
                "loan_id": loan.loan_id,
                "status": "approved",
                "book": response.json(),
                "trace_id": trace_id(),
            }
        except (httpx.HTTPStatusError, httpx.RequestError) as exc:
            span.record_exception(exc)
            span.set_status(Status(StatusCode.ERROR))
            logger.error(
                "No se pudo aprobar el préstamo",
                extra={"loan_id": loan.loan_id, "book_id": loan.book_id, "scenario": scenario, "error": str(exc)},
            )
            raise HTTPException(status_code=502, detail="Falló el servicio de catálogo") from exc
        finally:
            elapsed_ms = record_operation(started, scenario, outcome)
            if elapsed_ms >= 1500:
                logger.warning(
                    "Préstamo con latencia alta",
                    extra={"loan_id": loan.loan_id, "scenario": scenario, "duration_ms": elapsed_ms},
                )
