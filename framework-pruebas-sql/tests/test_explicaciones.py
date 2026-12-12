"""
Recuadros «¿Qué es esto?» de cada pantalla (lenguaje llano para quien no sabe de bases de datos). Comprobación estática del JS.
"""
import re
from pathlib import Path

NAV = Path(__file__).resolve().parents[1] / "frontend" / "js" / "modulos" / "navegacion.js"
SECCIONES = {"inicio", "analisis", "historial", "dashboard", "proyectos", "conexiones", "casos", "suites", "usuarios", "actividad"}


def test_todas_las_pantallas_tienen_explicacion_y_se_puede_cerrar():
    js = NAV.read_text(encoding="utf-8")
    bloque = js[js.index("const EXPLICACIONES"):js.index("function explicacionCerrada")]
    assert set(re.findall(r"^\s{4}(\w+):", bloque, flags=re.M)) == SECCIONES
    assert "mostrarExplicacion(section);" in js and "Entendido" in js
    assert "try { localStorage" in js          # el almacenamiento puede fallar: nunca debe romper la pantalla
    for texto in re.findall(r": '(.+)',?$", bloque, flags=re.M):
        assert len(texto) > 80                 # explicaciones reales, no vacías
