# Framework SQL QA

Comprobaciones SQL sobre **Oracle** sin salir de VS Code: importa casos desde Excel, ejecuta suites, exporta los resultados y revisa el historial de ejecuciones. Es la integración con VS Code del proyecto **Framework de pruebas SQL** (Base de Datos II, Universidad Privada de Tacna).

Cada comprobación termina en **PASS** (coincide con lo esperado), **FAIL** (se ejecutó pero no coincide) o **ERROR** (no se pudo ejecutar). Los cambios de datos de prueba se revierten con ROLLBACK y las sentencias peligrosas (DROP, ALTER, TRUNCATE…) se rechazan antes de conectar.

## Comandos

Pulse `Ctrl+Shift+P` y escriba **SQL QA**:

| Comando | Qué hace |
| --- | --- |
| **SQL QA: Importar casos desde Excel** | Valida el archivo `.xlsx` sin guardar y, si no hay errores, importa los casos. |
| **SQL QA: Ejecutar suite** | Ejecuta una suite contra Oracle, muestra el código de salida (0 PASS, 1 FAIL, 2 ERROR) y abre el reporte. La contraseña se pide oculta y no se guarda. |
| **SQL QA: Ver historial de ejecuciones** | Abre un panel con las últimas ejecuciones: estado en color, caso, suite, duración, origen y usuario. |
| **SQL QA: Exportar resultados a Excel** | Guarda los resultados en un `.xlsx` con PASS/FAIL/ERROR coloreado. |

## Requisitos

- Python 3.11 o superior con las dependencias del proyecto (`pip install -r framework-pruebas-sql/requirements.txt`).
- El repositorio del proyecto abierto en VS Code: <https://github.com/UPT-FAING-EPIS/si783-2026-ii-si783-2026-ii-proyecto-group-4>
- Para ejecutar suites, una base Oracle 12.1 o posterior accesible desde la computadora.

## Cómo funciona

La extensión es un lanzador de la CLI del proyecto (`python -m app.cli`), la misma que usan la aplicación web y GitHub Actions. La contraseña de Oracle viaja por una variable de entorno, nunca por argumentos, y solo se admite el ambiente TEST.

**Importante:** el historial que muestra la extensión es el **local** de esta computadora (la base interna de la CLI). La aplicación web tiene su propio historial en el servidor: no se mezclan.

## Ajustes

- `frameworkSql.python`: comando de Python que tiene las dependencias (por defecto `python`).
- `frameworkSql.appPath`: carpeta `framework-pruebas-sql` (vacío = la del espacio de trabajo abierto).

## Documentación

Documentación técnica del proyecto: <https://ssjkvinf.github.io/si783-grupo4-docs/>
