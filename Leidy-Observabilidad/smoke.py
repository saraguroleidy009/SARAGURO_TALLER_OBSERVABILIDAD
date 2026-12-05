import time
import httpx

BASE = "http://loans:8000"
cases = [("ok", 200), ("slow", 200), ("error", 502)]

with httpx.Client(timeout=15.0) as client:
    for _ in range(120):
        try:
            if client.get("http://apm:8200/").status_code < 500:
                break
        except httpx.RequestError:
            pass
        time.sleep(1)
    else:
        raise SystemExit("APM Server no estuvo disponible")
    for _ in range(30):
        try:
            if client.get(f"{BASE}/health").status_code == 200:
                break
        except httpx.RequestError:
            pass
        time.sleep(1)
    else:
        raise SystemExit("loans no estuvo disponible")

    for scenario, expected in cases:
        response = client.post(
            f"{BASE}/loans",
            params={"scenario": scenario},
            json={
                "loan_id": f"L-{scenario}",
                "book_id": "B-101",
                "reader_id": "R-7",
            },
        )
        print(scenario, response.status_code, response.text, flush=True)
        assert response.status_code == expected, (scenario, response.text)
        if scenario != "error":
            assert len(response.json()["trace_id"]) == 32
            assert response.json()["book"]["trace_id"] == response.json()["trace_id"]

print("Tres escenarios verificados: éxito, latencia y excepción.")

