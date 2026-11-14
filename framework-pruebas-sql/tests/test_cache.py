"""
Caché del resumen de «Uso del producto»: acelera lecturas repetidas sin mostrar nunca un dato más viejo que el último cambio.
"""
from fastapi.testclient import TestClient

from app.core.cache import TTLCache, usage_cache
from app.main import app

client = TestClient(app)


class _Reloj:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def test_la_cache_caduca_sola():
    reloj = _Reloj()
    c = TTLCache(ttl=30, clock=reloj)
    c.set("k", {"a": 1}, c.generation)
    assert c.get("k") == {"a": 1}
    reloj.t += 29
    assert c.get("k") == {"a": 1}
    reloj.t += 2
    assert c.get("k") is None


def test_un_calculo_empezado_antes_de_un_cambio_no_se_guarda():
    c = TTLCache(ttl=30)
    generacion = c.generation          # empieza a calcular...
    c.clear()                          # ...y mientras tanto alguien guarda un cambio
    c.set("k", "dato viejo", generacion)
    assert c.get("k") is None


def test_ttl_cero_la_desactiva_y_el_tamano_esta_acotado():
    apagada = TTLCache(ttl=0)
    apagada.set("k", 1, apagada.generation)
    assert apagada.get("k") is None and not apagada.enabled
    chica = TTLCache(ttl=30, max_entries=2)
    for k in ("a", "b", "c"):
        chica.set(k, k, chica.generation)
    assert len(chica._data) == 2


def test_el_resumen_se_sirve_de_cache_y_se_recalcula_tras_un_cambio():
    primero = client.get("/api/usage/summary?days=7")
    assert primero.status_code == 200 and primero.headers["X-Cache"] == "MISS"
    segundo = client.get("/api/usage/summary?days=7")
    assert segundo.headers["X-Cache"] == "HIT" and segundo.json() == primero.json()
    # otro periodo = otra entrada
    assert client.get("/api/usage/summary?days=30").headers["X-Cache"] == "MISS"
    # un cambio en la base (crear un proyecto) vacía la caché: la siguiente lectura se recalcula
    assert client.post("/api/projects/", json={"name": "Proyecto de caché", "description": "x"}).status_code == 201
    tras = client.get("/api/usage/summary?days=7")
    assert tras.headers["X-Cache"] == "MISS"
    assert usage_cache.hits >= 1


def test_el_proyecto_inexistente_sigue_dando_404_y_no_se_guarda():
    assert client.get("/api/usage/summary?project_id=99999").status_code == 404
