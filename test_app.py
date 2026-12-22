import pytest
from fastapi.testclient import TestClient

import ai
import data
from main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def sin_llave(monkeypatch):
    """Las pruebas nunca llaman a la IA real."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


def ask(question):
    return client.post("/api/chat", json={"question": question}).json()


def test_datos_cargados():
    assert data.dates()[0] == "2026-02-01" and data.dates()[-1] == "2026-02-11"


def test_dashboard_y_filtro_de_horas():
    body = client.get("/api/dashboard", params={"date_from": "2026-02-10", "date_to": "2026-02-10",
                                                "hour_from": 15, "hour_to": 16}).json()
    assert {h["hour"] for h in body["heatmap"]} == {15, 16}


def test_detecta_la_caida_del_10_de_febrero():
    assert any(i["fecha"] == "2026-02-10" and i["caida_maxima_pct"] > 40 for i in data.incidents())


def test_chat_sin_ia_responde_con_cifras():
    body = ask("Compara el 9 de febrero vs el 10 de febrero")
    assert body["source"] == "reglas"
    assert set(body["result"]) == {"2026-02-09", "2026-02-10", "caidas_detectadas"}
    assert body["result"]["caidas_detectadas"][0]["fecha"] == "2026-02-10"
    assert "Atención: caída" in body["answer"]


def test_chat_no_inventa_fuera_de_alcance():
    assert "nota" in ask("¿En qué ciudad hay más tiendas cerradas?")["result"]


def test_fecha_sin_datos():
    assert "nota" in ask("resumen del 25 de febrero")["result"]


def test_entradas_invalidas():
    assert client.post("/api/chat", json={"question": ""}).status_code == 422
    assert client.get("/api/dashboard", params={"date_from": "x", "date_to": "y"}).status_code == 422


def test_si_la_ia_falla_usa_reglas(monkeypatch):
    def falla(*_):
        raise RuntimeError("caida")

    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    monkeypatch.setattr(ai, "call", falla)
    assert ask("¿Cuál fue la peor caída?")["source"] == "reglas"
