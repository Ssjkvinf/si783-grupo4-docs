"""
Registro de actividad: quién ingresó, quién salió y qué hizo cada cuenta.

Se guarda en la base interna para que un ADMIN lo consulte desde la aplicación. No se guardan contraseñas, cookies,
direcciones IP, el SQL ni los resultados de las consultas: solo cuándo, qué cuenta, qué acción y si se aceptó.
"""
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, String

from app.core.database import Base


def get_utc_now():
    return datetime.now(timezone.utc)


class ActivityLog(Base):
    __tablename__ = "activity_log"

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=get_utc_now, index=True)
    username = Column(String(50), nullable=True, index=True)
    category = Column(String(20), nullable=False, index=True)
    action = Column(String(160), nullable=False)
    method = Column(String(8), nullable=False)
    path = Column(String(200), nullable=False)
    status_code = Column(Integer, nullable=False)
    duration_ms = Column(Integer, nullable=True)
