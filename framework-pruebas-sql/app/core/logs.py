"""
Registro (logs) de la aplicación: una línea por evento, a la salida estándar (Docker la recoge con `docker logs`).

Qué se registra: peticiones HTTP, ingresos (correctos, fallidos y bloqueos) y ejecuciones de pruebas.
Qué NUNCA se registra: contraseñas, cookies, tokens, el SQL ni los resultados de las consultas.
El nivel se cambia con LOG_LEVEL (INFO por defecto).
"""
import logging
import os
import sys
from collections import deque
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import List, Optional

NOMBRE = "framework"
MAXIMO_EN_PANTALLA = 500
_ultimas: deque = deque(maxlen=MAXIMO_EN_PANTALLA)


class _EnMemoria(logging.Handler):
    """Guarda las últimas líneas para mostrarlas al administrador en la web."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            _ultimas.append(self.format(record))
        except Exception:
            self.handleError(record)


def _archivo() -> Optional[Path]:
    """Junto a la base interna, si es un SQLite con ruta absoluta (en producción, el volumen /data)."""
    url = os.getenv("FRAMEWORK_DB_URL", "")
    if not url.startswith("sqlite:///"):
        return None
    base = Path(url[len("sqlite:///"):])
    return base.parent / "servidor.log" if base.is_absolute() and base.parent.is_dir() else None


def ultimas_lineas() -> List[str]:
    """Las últimas líneas del log, de la más antigua a la más reciente."""
    return list(_ultimas)


def configurar_logs() -> logging.Logger:
    logger = logging.getLogger(NOMBRE)
    if logger.handlers:
        return logger
    nivel = getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO)
    manejadores = [logging.StreamHandler(sys.stdout), _EnMemoria()]
    ruta = _archivo()
    if ruta:
        try:  # así el log visible sobrevive a reinicios y despliegues; si no se puede escribir, queda en memoria
            if ruta.exists():
                _ultimas.extend(ruta.read_text(encoding="utf-8", errors="replace").splitlines()[-MAXIMO_EN_PANTALLA:])
            manejadores.append(RotatingFileHandler(ruta, maxBytes=1_000_000, backupCount=1, encoding="utf-8"))
        except OSError:
            pass
    formato = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s", "%Y-%m-%dT%H:%M:%S%z")
    for manejador in manejadores:
        manejador.setFormatter(formato)
        logger.addHandler(manejador)
    logger.setLevel(nivel)
    logger.propagate = False
    return logger


def obtener(sufijo: str) -> logging.Logger:
    """Logger hijo (p. ej. framework.acceso). Hereda el formato y el nivel de configurar_logs()."""
    configurar_logs()
    return logging.getLogger(f"{NOMBRE}.{sufijo}")


def limpio(valor: object, maximo: int = 60) -> str:
    """Texto seguro para una línea de log: sin saltos de línea (evita falsificar líneas) y acotado."""
    return " ".join(str(valor).split())[:maximo]
