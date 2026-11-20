"""
CLI `history`: lista las últimas ejecuciones de la base interna local (la que usa la extensión de VS Code).
"""
import json

import pytest

from app import cli
from app.models.history import ExecutionHistory
from app.models.project import Project
from app.models.suite import TestSuite
from app.models.test_case import TestCase
import conftest


def _sembrar():
    db = conftest.TestingSessionLocal()
    try:
        p = Project(name="Demo", description="x")
        db.add(p)
        db.commit()
        tc = TestCase(project_id=p.id, name="Hay 5 productos", sql_query="SELECT COUNT(*) FROM T", expected_result="5", validation_type="SCALAR_VALUE")
        su = TestSuite(project_id=p.id, name="Reglas demo")
        db.add_all([tc, su])
        db.commit()
        for estado in ("PASS", "FAIL", "ERROR"):
            db.add(ExecutionHistory(project_id=p.id, test_case_id=tc.id, suite_id=su.id, status=estado, duration_ms=12.34,
                                    executed_sql="SELECT 1", trigger_source="CLI", executed_by="cli",
                                    error_message="DPY-6005: sin conexión\nlínea 2" if estado == "ERROR" else None))
        db.add(ExecutionHistory(project_id=p.id, status="PASS", duration_ms=1.0, executed_sql="SELECT 2", trigger_source="INICIO"))
        db.commit()
    finally:
        db.close()


def test_history_json_lista_lo_mas_reciente_primero(capsys):
    _sembrar()
    assert cli.main(["history", "--project", "Demo", "--limit", "3", "--json"], session_factory=conftest.TestingSessionLocal) == 0
    datos = json.loads(capsys.readouterr().out)
    assert datos["total"] == 4 and datos["mostradas"] == 3
    ids = [e["id"] for e in datos["ejecuciones"]]
    assert ids == sorted(ids, reverse=True)
    ultimo = datos["ejecuciones"][0]
    assert ultimo["caso"] == "Prueba rápida" and ultimo["origen"] == "INICIO"
    con_error = next(e for e in datos["ejecuciones"] if e["estado"] == "ERROR")
    assert con_error["caso"] == "Hay 5 productos" and con_error["suite"] == "Reglas demo" and con_error["usuario"] == "cli"
    assert "DPY-6005" in con_error["error"]


def test_history_texto_y_validaciones(capsys):
    _sembrar()
    assert cli.main(["history"], session_factory=conftest.TestingSessionLocal) == 0
    assert "4 de 4 ejecuciones" in capsys.readouterr().out
    assert cli.main(["history", "--limit", "0"], session_factory=conftest.TestingSessionLocal) == cli.EXIT_USAGE
    assert cli.main(["history", "--project", "NoExiste"], session_factory=conftest.TestingSessionLocal) == cli.EXIT_USAGE


def test_history_sin_ejecuciones_no_falla(capsys):
    assert cli.main(["history", "--json"], session_factory=conftest.TestingSessionLocal) == 0
    datos = json.loads(capsys.readouterr().out)
    assert datos["total"] == 0 and datos["ejecuciones"] == []
