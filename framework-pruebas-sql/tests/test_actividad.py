"""
Registro de actividad (APP_ACCESS_ENABLED=true): ingresos, salidas y acciones por cuenta, visibles solo para el ADMIN.
"""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.core import logs
from app.main import app
from app.models.history import ExecutionHistory
from app.models.project import Project
from app.services import activity_service

ADMIN = "admin"
CLAVE_ADMIN = "clave" + "-admin-ficticia"
CLAVE_TESTER = "Tester" + "2026ficticia"


@pytest.fixture(autouse=True)
def acceso_activado(monkeypatch):
    monkeypatch.setenv("APP_ACCESS_ENABLED", "true")
    monkeypatch.setenv("APP_ACCESS_USERNAME", ADMIN)
    monkeypatch.setenv("APP_ACCESS_PASSWORD", CLAVE_ADMIN)
    monkeypatch.setenv("APP_SESSION_SECRET", "secreto-de-prueba-ficticio")
    monkeypatch.setenv("ENVIRONMENT", "development")


def _ingresar(usuario=ADMIN, clave=CLAVE_ADMIN):
    c = TestClient(app)
    return c, c.post("/api/login", json={"username": usuario, "password": clave})


def _eventos(admin, **filtros):
    return admin.get("/api/activity/events", params=filtros).json()["eventos"]


def test_quedan_el_ingreso_la_accion_y_la_salida():
    admin, _ = _ingresar()
    assert admin.post("/api/users", json={"username": "ana.qa", "password": CLAVE_TESTER}).status_code == 201
    ana, r = _ingresar("ana.qa", CLAVE_TESTER)
    assert r.status_code == 200
    assert ana.post("/api/logout").status_code == 200

    de_ana = [e["accion"] for e in _eventos(admin, username="ana.qa")]
    assert de_ana == ["Salió del sistema", "Ingresó al sistema"]
    fila = next(p for p in admin.get("/api/activity/summary").json()["personas"] if p["usuario"] == "ana.qa")
    assert (fila["ingresos"], fila["salidas"]) == (1, 1)
    assert "Creó un usuario" in [e["accion"] for e in _eventos(admin, category="cuenta")]


def test_un_tester_no_puede_ver_la_actividad_y_el_intento_no_la_altera():
    admin, _ = _ingresar()
    admin.post("/api/users", json={"username": "ana.qa", "password": CLAVE_TESTER})
    ana, _ = _ingresar("ana.qa", CLAVE_TESTER)
    for ruta in ("/api/activity/summary", "/api/activity/events", "/api/activity/export"):
        assert ana.get(ruta).status_code == 403
    assert ana.post("/api/projects/", json={"name": "x", "description": "y"}).status_code == 403
    rechazada = _eventos(admin, username="ana.qa", category="cambio")[0]
    assert rechazada["aceptado"] is False and rechazada["codigo"] == 403


def test_los_ingresos_fallidos_no_guardan_nombres_inexistentes():
    clave_por_error = "Clave" + "Escrita123"
    _ingresar(clave_por_error, "otra-cosa-123")
    _ingresar(ADMIN, "incorrecta-123")
    admin, _ = _ingresar()
    fallidos = [e for e in _eventos(admin, category="sesion") if not e["aceptado"]]
    assert [e["usuario"] for e in fallidos] == [ADMIN, None]
    assert clave_por_error not in admin.get("/api/activity/export").text
    assert admin.get("/api/activity/summary").json()["ingresos_rechazados"] == 2


def test_el_csv_se_descarga_con_cabecera_y_filas():
    admin, _ = _ingresar()
    r = admin.get("/api/activity/export")
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    assert "Ingresó al sistema" in r.text and '"Cuenta"' in r.text


def test_las_consultas_no_se_registran_y_las_ejecuciones_si():
    assert activity_service.describir("GET", "/api/history/") is None
    assert activity_service.describir("POST", "/api/execute/suite/3") == ("ejecucion", "Ejecutó la suite n.º 3")
    assert activity_service.describir("POST", "/api/projects/")[1] == "Creó un proyecto"


def test_cada_ruta_que_modifica_algo_tiene_su_frase():
    """Si se añade una ruta de escritura y no se describe aquí, quedaría fuera del registro sin que nadie lo note."""
    sin_frase = []
    anotadas_por_la_propia_ruta = {"/api/login", "/api/register"}
    consultas_por_post = {"/api/rules/build"}
    for ruta, metodos in app.openapi()["paths"].items():
        for metodo in metodos:
            if metodo == "get" or ruta in anotadas_por_la_propia_ruta | consultas_por_post:
                continue
            concreta = ruta
            while "{" in concreta:
                concreta = concreta[:concreta.index("{")] + "1" + concreta[concreta.index("}") + 1:]
            if activity_service.describir(metodo.upper(), concreta) is None:
                sin_frase.append(f"{metodo.upper()} {ruta}")
    assert sin_frase == []


def test_las_ejecuciones_del_historial_aparecen_con_su_cuenta_y_fecha(setup_isolated_db):
    admin, _ = _ingresar()
    antes = (datetime.now(timezone.utc) - timedelta(days=5)).replace(microsecond=0)
    db = setup_isolated_db
    proyecto = Project(name="Demo")
    db.add(proyecto)
    db.commit()
    for fraccion, quien, estado in ((0, "invitado", "PASS"), (1, "invitado", "FAIL"), (2, None, "ERROR")):
        db.add(ExecutionHistory(project_id=proyecto.id, status=estado, executed_at=antes + timedelta(microseconds=fraccion), duration_ms=12.6,
                                executed_sql="SELECT 1 FROM dual", executed_by=quien))
    db.commit()

    de_invitado = _eventos(admin, username="invitado")
    assert [(e["resultado"], e["accion"], e["duracion_ms"]) for e in de_invitado] == [
        ("FAIL", "Ejecutó una prueba rápida", 13), ("PASS", "Ejecutó una prueba rápida", 13)]
    assert [e["resultado"] for e in _eventos(admin, username="sin usuario", category="ejecucion")] == ["ERROR"]
    todo = admin.get("/api/activity/events", params={"limit": 2, "skip": 1}).json()
    assert todo["total"] == 4 and [e["resultado"] for e in todo["eventos"]] == ["ERROR", "FAIL"]
    assert admin.get("/api/activity/summary").json()["ejecuciones"] == 3
    csv = admin.get("/api/activity/export").text
    assert '"invitado"' in csv and '"FAIL"' in csv and '"SELECT 1 FROM dual"' in csv
    assert de_invitado[0]["sql"] == "SELECT 1 FROM dual"
    assert _eventos(admin, category="sesion", username="invitado") == []


def test_dias_de_uso_y_visitas_salen_del_historial(setup_isolated_db):
    admin, _ = _ingresar()
    mediodia = (datetime.now(timezone.utc) - timedelta(days=5)).replace(hour=12, minute=0, second=0, microsecond=0)
    db = setup_isolated_db
    proyecto = Project(name="Demo")
    db.add(proyecto)
    db.commit()
    # Tres pruebas seguidas, otra dos horas después y otra al día siguiente: 2 días y 3 visitas.
    for minutos in (0, 10, 35, 155, 24 * 60):
        db.add(ExecutionHistory(project_id=proyecto.id, status="PASS", executed_at=mediodia + timedelta(minutes=minutos),
                                duration_ms=1, executed_sql="SELECT 1 FROM dual", executed_by="invitado"))
    db.commit()
    resumen = admin.get("/api/activity/summary", params={"tz": 300}).json()
    fila = next(p for p in resumen["personas"] if p["usuario"] == "invitado")
    assert (fila["dias_uso"], fila["visitas"], fila["ejecuciones"], fila["ingresos"]) == (2, 3, 5, 0)


def test_el_log_del_servidor_lo_ve_solo_el_admin_y_sin_datos_sensibles():
    clave_por_error = "Clave" + "Tecleada987"
    _ingresar(clave_por_error, "otra-cosa-123")
    admin, _ = _ingresar()
    admin.post("/api/users", json={"username": "ana.qa", "password": CLAVE_TESTER})
    lineas = "\n".join(admin.get("/api/activity/logs").json()["lineas"])
    assert "ingreso correcto usuario=admin" in lineas and "ip=(oculta)" in lineas and "ip=testclient" not in lineas
    assert "usuario=(no existe)" in lineas and clave_por_error not in lineas and CLAVE_ADMIN not in lineas
    ana, _ = _ingresar("ana.qa", CLAVE_TESTER)
    assert ana.get("/api/activity/logs").status_code == 403


def test_el_log_se_guarda_junto_a_la_base_solo_con_ruta_absoluta(monkeypatch, tmp_path):
    monkeypatch.setenv("FRAMEWORK_DB_URL", "sqlite:///" + (tmp_path / "interna.db").as_posix())
    assert logs._archivo() == tmp_path / "servidor.log"
    monkeypatch.setenv("FRAMEWORK_DB_URL", "sqlite:///./interna.db")
    assert logs._archivo() is None
