"""
Actividad y registros (solo ADMIN): quién ingresó, quién salió, qué hizo y con qué resultado.
"""
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.security.acceso import requiere_admin
from app.services import activity_service

router = APIRouter(dependencies=[Depends(requiere_admin)])

Categoria = Optional[Literal["sesion", "ejecucion", "cambio", "cuenta", "descarga"]]


@router.get("/activity/summary")
def resumen_de_actividad(days: int = Query(30, ge=1, le=365), tz: int = Query(0, ge=-840, le=840),
                         db: Session = Depends(get_db)):
    """Totales del periodo y una fila por cuenta."""
    return activity_service.resumen(db, days, tz)


@router.get("/activity/events")
def eventos_de_actividad(
    days: int = Query(30, ge=1, le=365),
    username: Optional[str] = Query(None, max_length=50),
    category: Categoria = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Registro línea por línea, de lo más reciente a lo más antiguo."""
    return activity_service.eventos(db, days, username, category, skip, limit)


@router.get("/activity/logs")
def log_del_servidor(limit: int = Query(200, ge=1, le=500), db: Session = Depends(get_db)):
    """Últimas líneas del log técnico del servidor, sin direcciones IP."""
    return {"lineas": activity_service.log_servidor(db, limit)}


@router.get("/activity/export")
def exportar_actividad(
    days: int = Query(30, ge=1, le=365),
    username: Optional[str] = Query(None, max_length=50),
    category: Categoria = Query(None),
    db: Session = Depends(get_db),
):
    """El mismo registro como CSV."""
    contenido = "﻿" + activity_service.csv_eventos(db, days, username, category)
    return Response(content=contenido, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="actividad.csv"'})
