from fastapi.testclient import TestClient

from app.main import app

cliente = TestClient(app)


def test_salud():
    respuesta = cliente.get("/health")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"status": "ok"}


def test_salud_v1():
    respuesta = cliente.get("/api/v1/health")
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["success"] is True
    assert cuerpo["data"]["status"] == "ok"
    assert cuerpo["data"]["database"] in ("up", "down")
    assert cuerpo["data"]["version"] == "1.0.0"


def test_listar_dispositivos():
    respuesta = cliente.get("/api/v1/dispositivos")
    assert respuesta.status_code == 200
    dispositivos = respuesta.json()
    assert len(dispositivos) >= 3
    assert dispositivos[0]["id"] == "led1"
    assert any(d["id"] == "clima1" for d in dispositivos)
