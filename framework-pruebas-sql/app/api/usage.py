"""
Dashboard de utilización: métricas de uso calculadas a partir de datos persistidos.
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.core.cache import usage_cache
from app.core.database import get_db
from app.core.logs import obtener
from app.models import project as models_project
from app.services.usage_service import build_summary

router = APIRouter()
log = obtener('cache')


@router.get("/usage/summary")
def get_usage_summary(
    response: Response,
    days: int = Query(30, ge=1, le=365, description="Días del periodo (incluye hoy, en UTC)"),
    project_id: Optional[int] = Query(None, description="Limitar a un proyecto; sin valor = todos"),
    db: Session = Depends(get_db),
):
    """
    Resumen de uso: ejecuciones por fecha, resultados, casos y suites más usados, origen y eventos.

    Se guarda en caché unos segundos (ver app/core/cache.py): la cabecera `X-Cache` indica HIT (de la caché) o MISS (recalculado).
    """
    if project_id and not db.query(models_project.Project).filter(models_project.Project.id == project_id).first():
        raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
    clave = ("usage_summary", days, project_id)
    guardado = usage_cache.get(clave)
    if guardado is not None:
        response.headers["X-Cache"] = "HIT"
        return guardado
    generacion = usage_cache.generation
    resumen = build_summary(db, days=days, project_id=project_id)
    usage_cache.set(clave, resumen, generacion)
    response.headers["X-Cache"] = "MISS" if usage_cache.enabled else "BYPASS"
    log.debug("resumen de uso recalculado days=%s project_id=%s", days, project_id)
    return resumen
