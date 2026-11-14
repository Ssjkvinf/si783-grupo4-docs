"""
Caché en memoria con caducidad (TTL) para las consultas de lectura más pesadas (hoy: el resumen de «Uso del producto»).

Reglas que la mantienen correcta:
  - Caduca sola (CACHE_TTL_SECONDS, 30 por defecto; 0 la desactiva).
  - Se vacía en CUALQUIER commit de la base interna: al crear un caso, ejecutar una prueba o registrar un evento, la siguiente
    lectura se recalcula. Así nunca se muestra un dato más viejo que el último cambio.
  - Si un cálculo empezó antes de un commit, su resultado no se guarda (contador de «generación»): evita guardar un dato ya viejo.
  - Es por proceso (cada contenedor tiene la suya) y está acotada (CACHE_MAX_ENTRIES) para no crecer sin límite.
"""
import os
import threading
import time
from typing import Any, Callable, Dict, Hashable, Optional, Tuple

from sqlalchemy import event
from sqlalchemy.orm import Session


class TTLCache:
    def __init__(self, ttl: float = 30.0, max_entries: int = 64, clock: Callable[[], float] = time.monotonic):
        self.ttl = ttl
        self.max_entries = max_entries
        self._clock = clock
        self._data: Dict[Hashable, Tuple[float, Any]] = {}
        self._lock = threading.Lock()
        self.generation = 0
        self.hits = 0
        self.misses = 0

    @property
    def enabled(self) -> bool:
        return self.ttl > 0

    def get(self, key: Hashable) -> Optional[Any]:
        if not self.enabled:
            return None
        with self._lock:
            item = self._data.get(key)
            if item and item[0] > self._clock():
                self.hits += 1
                return item[1]
            if item:
                del self._data[key]
            self.misses += 1
            return None

    def set(self, key: Hashable, value: Any, generation: int) -> None:
        """Guarda el valor solo si no hubo cambios (commits) desde que se empezó a calcular (`generation`)."""
        if not self.enabled:
            return
        with self._lock:
            if generation != self.generation:
                return
            if len(self._data) >= self.max_entries:
                self._data.pop(min(self._data, key=lambda k: self._data[k][0]))   # descarta la que caduca antes
            self._data[key] = (self._clock() + self.ttl, value)

    def clear(self) -> None:
        with self._lock:
            self._data.clear()
            self.generation += 1


usage_cache = TTLCache(ttl=float(os.getenv("CACHE_TTL_SECONDS", "30")), max_entries=int(os.getenv("CACHE_MAX_ENTRIES", "64")))


@event.listens_for(Session, "after_commit")
def _vaciar_cache_al_guardar(session) -> None:
    usage_cache.clear()
