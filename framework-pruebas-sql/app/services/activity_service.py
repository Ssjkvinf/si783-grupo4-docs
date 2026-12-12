"""
Registro de actividad: traduce cada petición que cambia algo a una frase entendible, la guarda y la resume para el ADMIN.

Registrar nunca debe romper la petición: cualquier fallo al escribir se anota en el log y se ignora.
"""
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.logs import obtener
from app.models.activity import ActivityLog
from app.models.history import ExecutionHistory
from app.models.user import User

log = obtener('actividad')

CATEGORIAS = {
    "sesion": "Ingresos y salidas",
    "ejecucion": "Ejecuciones",
    "cambio": "Cambios",
    "cuenta": "Cuentas",
    "descarga": "Descargas",
}

_N = r"(\d+)"

# (método, expresión de la ruta, categoría, frase). {0} y {1} son los números que aparecen en la ruta.
# El ingreso y la solicitud de cuenta no están aquí: los anota app/api/users.py, que sabe cómo terminaron.
_ACCIONES: List[Tuple[str, str, str, str]] = [
    ("POST", r"/api/logout", "sesion", "Salió del sistema"),
    ("POST", r"/api/me/password", "cuenta", "Cambió su contraseña"),
    ("POST", r"/api/users", "cuenta", "Creó un usuario"),
    ("PATCH", rf"/api/users/{_N}", "cuenta", "Modificó el usuario n.º {0}"),
    ("DELETE", rf"/api/users/{_N}", "cuenta", "Eliminó el usuario n.º {0}"),
    ("POST", rf"/api/users/{_N}/reset-password", "cuenta", "Asignó una contraseña al usuario n.º {0}"),
    ("POST", r"/api/execute/(?:raw|quick)", "ejecucion", "Ejecutó una prueba rápida"),
    ("POST", rf"/api/execute/test-case/{_N}", "ejecucion", "Ejecutó el caso n.º {0}"),
    ("POST", rf"/api/execute/suite/{_N}", "ejecucion", "Ejecutó la suite n.º {0}"),
    ("POST", r"/api/demo/guided", "ejecucion", "Ejecutó la demostración guiada"),
    ("POST", r"/api/demo/scenario", "cambio", "Cargó el escenario de demostración"),
    ("POST", r"/api/analysis/table", "ejecucion", "Analizó una tabla"),
    ("POST", r"/api/analysis/save-suite", "cambio", "Guardó una suite desde el análisis de una tabla"),
    ("POST", r"/api/projects", "cambio", "Creó un proyecto"),
    ("PUT", rf"/api/projects/{_N}", "cambio", "Modificó el proyecto n.º {0}"),
    ("DELETE", rf"/api/projects/{_N}", "cambio", "Eliminó el proyecto n.º {0}"),
    ("POST", r"/api/connections", "cambio", "Creó una conexión Oracle"),
    ("PUT", rf"/api/connections/{_N}", "cambio", "Modificó la conexión n.º {0}"),
    ("DELETE", rf"/api/connections/{_N}", "cambio", "Eliminó la conexión n.º {0}"),
    ("POST", rf"/api/connections/{_N}/test", "ejecucion", "Probó la conexión n.º {0}"),
    ("POST", r"/api/test-cases", "cambio", "Creó un caso de prueba"),
    ("PUT", rf"/api/test-cases/{_N}", "cambio", "Modificó el caso n.º {0}"),
    ("DELETE", rf"/api/test-cases/{_N}", "cambio", "Eliminó el caso n.º {0}"),
    ("POST", r"/api/suites", "cambio", "Creó una suite"),
    ("PUT", rf"/api/suites/{_N}", "cambio", "Modificó la suite n.º {0}"),
    ("DELETE", rf"/api/suites/{_N}", "cambio", "Eliminó la suite n.º {0}"),
    ("POST", rf"/api/suites/{_N}/test-cases/{_N}", "cambio", "Añadió a la suite n.º {0} el caso n.º {1}"),
    ("DELETE", rf"/api/suites/{_N}/test-cases/{_N}", "cambio", "Quitó de la suite n.º {0} el caso n.º {1}"),
    ("POST", r"/api/excel/cases/import", "cambio", "Importó casos desde Excel"),
    ("GET", r"/api/excel/template", "descarga", "Descargó la plantilla de Excel"),
    ("GET", r"/api/excel/cases/export", "descarga", "Exportó casos a Excel"),
    ("GET", r"/api/excel/results/export", "descarga", "Exportó resultados a Excel"),
    ("GET", r"/api/history/runs/[^/]+/report", "descarga", "Abrió el reporte de una corrida"),
]

_COMPILADAS = [(m, re.compile(patron + r"/?$"), cat, frase) for m, patron, cat, frase in _ACCIONES]


def describir(metodo: str, ruta: str) -> Optional[Tuple[str, str]]:
    """(categoría, frase) de la petición, o None si es solo una consulta que no interesa registrar."""
    for m, patron, categoria, frase in _COMPILADAS:
        if m == metodo:
            coincide = patron.match(ruta)
            if coincide:
                return categoria, frase.format(*coincide.groups())
    return None


def anotar(db: Session, username: Optional[str], categoria: str, accion: str, metodo: str, ruta: str,
           status_code: int, duration_ms: Optional[int] = None) -> None:
    """Guarda una línea de actividad. No lanza excepciones."""
    try:
        db.add(ActivityLog(username=username, category=categoria, action=accion[:160], method=metodo,
                           path=ruta[:200], status_code=status_code, duration_ms=duration_ms))
        db.commit()
    except Exception as e:  # el registro no puede tumbar la aplicación
        db.rollback()
        log.warning('no se pudo anotar la actividad: %s', type(e).__name__)


def _iso(fecha: Optional[datetime]) -> Optional[str]:
    """Fecha en UTC con zona explícita, para que el navegador la muestre en la hora local."""
    if fecha is None:
        return None
    if fecha.tzinfo is None:
        fecha = fecha.replace(tzinfo=timezone.utc)
    return fecha.astimezone(timezone.utc).isoformat(timespec="seconds")


def _desde(dias: int) -> datetime:
    ahora = datetime.now(timezone.utc).replace(tzinfo=None)
    return (ahora - timedelta(days=dias - 1)).replace(hour=0, minute=0, second=0, microsecond=0)


def _consulta(db: Session, dias: int, username: Optional[str], categoria: Optional[str]):
    q = db.query(ActivityLog).filter(ActivityLog.created_at >= _desde(dias))
    if username:
        q = q.filter(ActivityLog.username == username)
    if categoria:
        q = q.filter(ActivityLog.category == categoria)
    return q.order_by(ActivityLog.id.desc())


def _fila(a: ActivityLog) -> Dict[str, Any]:
    return {"id": a.id, "fecha": _iso(a.created_at), "usuario": a.username, "categoria": a.category,
            "accion": a.action, "aceptado": a.status_code < 400, "codigo": a.status_code, "duracion_ms": a.duration_ms}


def eventos(db: Session, dias: int, username: Optional[str] = None, categoria: Optional[str] = None,
            skip: int = 0, limit: int = 50) -> Dict[str, Any]:
    q = _consulta(db, dias, username, categoria)
    return {"total": q.count(), "eventos": [_fila(a) for a in q.offset(skip).limit(limit).all()]}


def por_persona(db: Session, dias: int) -> List[Dict[str, Any]]:
    """Una fila por cuenta: ingresos, acciones y resultados de sus ejecuciones en el periodo."""
    desde = _desde(dias)
    personas: Dict[str, Dict[str, Any]] = {}

    def persona(nombre: str) -> Dict[str, Any]:
        return personas.setdefault(nombre, {
            "usuario": nombre, "nombre": None, "rol": None, "ultimo_ingreso": None, "ultima_actividad": None,
            "ingresos": 0, "salidas": 0, "acciones": 0, "ejecuciones": 0, "pass": 0, "fail": 0, "error": 0,
        })

    for u in db.query(User).all():
        fila = persona(u.username)
        fila["nombre"], fila["rol"], fila["ultimo_ingreso"] = u.full_name, u.role, _iso(u.last_login_at)

    for a in db.query(ActivityLog).filter(ActivityLog.created_at >= desde, ActivityLog.username.isnot(None)).order_by(ActivityLog.id):
        fila = persona(a.username)
        fila["ultima_actividad"] = _iso(a.created_at)
        if a.status_code >= 400:
            continue
        if a.path == "/api/login":
            fila["ingresos"] += 1
        elif a.path == "/api/logout":
            fila["salidas"] += 1
        else:
            fila["acciones"] += 1

    conteo = (db.query(ExecutionHistory.executed_by, ExecutionHistory.status, func.count(ExecutionHistory.id))
              .filter(ExecutionHistory.executed_at >= desde)
              .group_by(ExecutionHistory.executed_by, ExecutionHistory.status))
    for nombre, estado, n in conteo:
        fila = persona(nombre or "sin usuario")
        fila["ejecuciones"] += n
        clave = (estado or "").lower()
        if clave in ("pass", "fail", "error"):
            fila[clave] += n

    return sorted(personas.values(), key=lambda p: (-p["ejecuciones"], -p["ingresos"], p["usuario"]))


def resumen(db: Session, dias: int) -> Dict[str, Any]:
    q = db.query(ActivityLog).filter(ActivityLog.created_at >= _desde(dias))
    ingresos = q.filter(ActivityLog.path == "/api/login")
    primera = db.query(func.min(ActivityLog.created_at)).scalar()
    return {
        "dias": dias,
        "registro_desde": _iso(primera),
        "ingresos": ingresos.filter(ActivityLog.status_code < 400).count(),
        "ingresos_rechazados": ingresos.filter(ActivityLog.status_code >= 400).count(),
        "salidas": q.filter(ActivityLog.path == "/api/logout", ActivityLog.status_code < 400).count(),
        "acciones": q.filter(ActivityLog.category != "sesion", ActivityLog.status_code < 400).count(),
        "categorias": CATEGORIAS,
        "personas": por_persona(db, dias),
    }


def csv_eventos(db: Session, dias: int, username: Optional[str] = None, categoria: Optional[str] = None) -> str:
    """CSV (separado por punto y coma, para Excel en español) con los eventos filtrados, hasta 10 000 filas."""
    def celda(valor: object) -> str:
        texto = "" if valor is None else str(valor)
        if texto[:1] in ("=", "+", "-", "@"):
            texto = "'" + texto  # evita que Excel lo interprete como fórmula
        return '"' + texto.replace('"', '""') + '"'

    lineas = [";".join(celda(c) for c in ("Fecha (UTC)", "Cuenta", "Tipo", "Acción", "Resultado", "Código", "Duración (ms)"))]
    for a in _consulta(db, dias, username, categoria).limit(10_000):
        f = _fila(a)
        lineas.append(";".join(celda(v) for v in (
            f["fecha"], f["usuario"] or "sin usuario", CATEGORIAS.get(f["categoria"], f["categoria"]), f["accion"],
            "Aceptado" if f["aceptado"] else "Rechazado", f["codigo"], f["duracion_ms"])))
    return "\r\n".join(lineas) + "\r\n"
