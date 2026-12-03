# Manual Técnico

Este manual explica cómo está construido el **Framework de pruebas SQL**, cómo se instala, cómo se prueba y cómo se publica. El uso de la aplicación está en el [Manual de Usuario](manual-usuario.md).

## 1. Qué hace el sistema

Ejecuta consultas SQL sobre una base **Oracle** que ya existe, compara el resultado con lo que la persona espera y guarda la evidencia. Cada comprobación termina en `PASS`, `FAIL` o `ERROR`.

Usa **dos bases de datos con papeles distintos**:

| Base | Para qué sirve |
| --- | --- |
| **Interna (SQLite)** | Datos del propio sistema: usuarios, proyectos, perfiles de conexión, casos, suites, historial y eventos de uso. |
| **Objetivo (Oracle)** | La base que se comprueba. El sistema no la crea ni copia sus datos; guarda como evidencia el resultado de cada ejecución (en `PRODUCTION` no guarda filas). |

La contraseña de Oracle se pide en cada ejecución y **no se guarda**.

## 2. Arquitectura y carpetas

Es una aplicación web en capas, en un solo servicio organizado por módulos. No hay una capa de repositorios separada: las rutas y los servicios consultan la base interna con el ORM.

| Carpeta o archivo | Contenido |
| --- | --- |
| `frontend/` | Interfaz web (HTML, CSS y JavaScript por módulos), servida en `/ui/`. |
| `app/main.py` | Punto de entrada: registra las rutas, controla la sesión, escribe el log de cada petición y agrega cabeceras de seguridad. |
| `app/api/` | Rutas de la API REST, un archivo por tema. |
| `app/security/` | Sesiones y roles (`acceso.py`, `auth.py`), política SQL (`sql_policy.py`) y destinos permitidos (`target_policy.py`). |
| `app/services/` | Lógica: ejecución, comparación automática, Excel, análisis de tablas, reportes y uso. |
| `app/engine/` | `executor.py` (conexión y ejecución en Oracle) y `validator.py` (patrón Strategy). |
| `app/models/` | Tablas (SQLAlchemy) y formatos de entrada y salida (Pydantic). |
| `app/core/` | Base interna, caché y logs. |
| `app/cli.py` | Línea de comandos; usa el mismo servicio de ejecución que la web. |
| `alembic/` | Migraciones de la base interna. |
| `infra/` | Oracle y Liquibase (`oracle/`), Docker Compose de producción (`production/`) y Terraform (`terraform/`). |
| `scripts/` | Despliegue, copias de seguridad, reportes y generación de documentación. |
| `tests/` | Pruebas automáticas con Pytest. |

Fuera de esta carpeta están `vscode-extension/`, `.github/workflows/` y el skill en `skills/`.

Los diagramas, el diccionario de datos y la referencia de la API se generan desde el código (ver la sección 12).

## 3. Cómo se procesa una ejecución

1. La interfaz envía la petición a la API (`app/api/executions.py`).
2. El servicio `run_single_test_case_execution` (`app/services/execution_service.py`) coordina cada caso.
3. El motor (`app/engine/executor.py`) revisa primero la sentencia con la política SQL. Si no está permitida, **no se conecta**.
4. Si está permitida, se conecta con `python-oracledb` en modo Thin, con `autocommit` desactivado, tiempo máximo por llamada (`ORACLE_CALL_TIMEOUT_MS`, 10 000 ms por defecto) y máximo de filas (`MAX_RESULT_ROWS`, 1000 por defecto).
5. En `INSERT`, `UPDATE` y `DELETE`, y cuando la ejecución falla, hace `ROLLBACK`. Nunca ejecuta `COMMIT`.
6. El servicio elige la forma de comparar (`ROW_COUNT`, `SCALAR_VALUE` o `EXISTS`) y decide `PASS` o `FAIL`. Si no se pudo ejecutar, es `ERROR`.
7. Guarda el resultado en el historial y escribe una línea de log.

Si un `ROLLBACK` de un cambio falla o no se puede verificar, el resultado es `ERROR`. El rollback no deshace secuencias ni lo que haga una transacción autónoma.

## 4. Política SQL

La política usa `sqlparse` para analizar el texto de la consulta.

- Solo admite **una sentencia**.
- Rechaza `CREATE`, `ALTER`, `DROP`, `TRUNCATE`, `GRANT`, `REVOKE`, `COMMIT`, `ROLLBACK`, `CALL`, `EXECUTE`, `BEGIN`, `DECLARE` y `MERGE`. No cuenta las palabras que estén entre comillas.
- `TEST`: `SELECT`, `INSERT`, `UPDATE` y `DELETE`.
- `STAGING`: lo mismo; los cambios de datos piden confirmación.
- `PRODUCTION`: solo `SELECT`, sin `FOR UPDATE`; no se muestran ni guardan filas.

Es un control sobre el texto: no sabe qué hace por dentro una función llamada desde un `SELECT`. Por eso se recomienda una cuenta Oracle con permisos mínimos.

## 5. Base interna

Tablas: `users`, `projects`, `connection_profiles`, `test_cases`, `test_suites`, `suite_test_case`, `execution_history` y `usage_events`. El detalle está en el [diccionario de datos](generated/diccionario-datos.md).

La tabla `connection_profiles` no tiene columna de contraseña. El esquema se versiona con Alembic:

```bash
alembic upgrade head                        # aplicar migraciones
alembic revision --autogenerate -m "texto"  # crear una nueva tras cambiar un modelo
```

En producción, `scripts/start_production.sh` aplica las migraciones al arrancar.

Los objetos Oracle de la demostración (tabla, índice, vista y datos) se versionan con **Liquibase** en `infra/oracle/liquibase/`. Los workflows los aplican sobre un Oracle desechable.

## 6. Instalación local

Se necesita Python 3.11 o superior (las pruebas locales se hicieron con 3.11; la imagen Docker y GitHub Actions usan 3.12) y Git. Docker solo hace falta para levantar un Oracle local.

Desde la carpeta `framework-pruebas-sql`, en PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

- Interfaz: `http://127.0.0.1:8000/ui/`
- Documentación de la API (Swagger): `http://127.0.0.1:8000/docs`

### Variables de entorno

Copie `.env.example` a `.env`. Para producción, la plantilla es `infra/production/.env.production.example`. Los archivos con valores reales no se suben al repositorio.

| Variable | Para qué sirve |
| --- | --- |
| `FRAMEWORK_DB_URL` | Ubicación de la base interna. |
| `APP_ACCESS_ENABLED` | Activa el ingreso con usuario. |
| `APP_ACCESS_USERNAME`, `APP_ACCESS_PASSWORD` | Primer administrador. |
| `APP_SESSION_SECRET` | Secreto para firmar las sesiones. |
| `APP_REGISTRATION_ENABLED` | Permite o no solicitar cuentas. |
| `ORACLE_ALLOWED_HOSTS` | Si se define, limita a qué servidores Oracle se puede conectar. |
| `MAX_RESULT_ROWS`, `ORACLE_CALL_TIMEOUT_MS` | Límites de cada consulta. |
| `CACHE_TTL_SECONDS`, `CACHE_MAX_ENTRIES` | Caché del resumen de uso. |
| `LOG_LEVEL` | Nivel de los logs (`INFO` por defecto). |

## 7. Línea de comandos

Se ejecuta con `python -m app.cli`. La contraseña de Oracle se lee de la variable `FW_ORACLE_PASSWORD`, nunca como argumento.

| Comando | Qué hace |
| --- | --- |
| `init-db` | Crea o actualiza la base interna. |
| `import-excel archivo.xlsx --project P` | Importa casos (`--dry-run` solo valida; `--create-project` crea el proyecto). |
| `run --project P --suite S ...` | Ejecuta una suite; también admite `--case` o `--all`. Reportes con `--markdown`, `--junit` y `--json`. |
| `history --project P` | Muestra las últimas ejecuciones guardadas en esa computadora. |
| `export-excel cases` o `results` | Exporta a Excel (`--project`, `--out`). |

Códigos de salida de `run`: `0` todo PASS, `1` hay FAIL, `2` hay ERROR, `3` uso inválido y `4` no hay casos.

El Excel de casos usa la hoja `Casos` con las columnas Nombre, Descripción, SQL, Validación, Esperado y Suites. Admite hasta 500 casos y 2 MB, sin fórmulas ni macros. Si una fila tiene un error, no se importa ninguna.

## 8. Extensión de Visual Studio Code y skill

La extensión [«Framework SQL QA»](https://marketplace.visualstudio.com/items?itemName=si783-grupo4.framework-sql-qa) está publicada en el Marketplace. Tiene cuatro comandos: importar casos desde Excel, ejecutar una suite, ver el historial y exportar resultados. No tiene lógica propia: llama a la línea de comandos, así que necesita la carpeta del proyecto abierta, Python con las dependencias y acceso a Oracle para ejecutar.

Su historial es el de la base interna de esa computadora; no se sincroniza con el de la web.

El skill `comprobaciones-sql` explica a un agente cómo ejecutar las suites respetando las reglas de seguridad. También hay tareas en `.vscode/tasks.json`.

## 9. Seguridad, caché, logs y telemetría

- **Contraseñas de usuarios:** hash PBKDF2-HMAC-SHA256 con sal.
- **Sesiones:** token firmado en una cookie `HttpOnly` y `SameSite=Strict` (`Secure` en producción), de 8 horas. Se anula al salir o al cambiar la contraseña o el rol.
- **Intentos fallidos:** 5 seguidos bloquean la cuenta 15 minutos; además hay un límite por dirección IP.
- **Caché:** el resumen de «Uso del producto» se guarda en memoria 30 s y se vacía con cada cambio en la base interna. La cabecera `X-Cache` indica `HIT` o `MISS`. La interfaz se revalida en cada carga (`Cache-Control: no-cache`).
- **Logs:** una línea por petición a la API, ingreso y ejecución. No registran contraseñas, cookies, SQL ni resultados. En el servidor: `docker logs --tail 20 framework_api_prod`.
- **Telemetría:** el panel «Uso del producto» (`GET /api/usage/summary`) se calcula con los datos guardados.

Los proyectos no tienen permisos separados por usuario: quienes tienen cuenta ven los mismos proyectos e historial. Solo el administrador crea o modifica proyectos, conexiones y usuarios.

## 10. Pruebas automáticas

```bash
python -m pytest -q                          # sin Oracle: las pruebas de Oracle se omiten
python -m pytest -q -m oracle_integration    # requiere un Oracle desechable
```

Resultado local del 29 de noviembre de 2026, sin Oracle: 544 pruebas, 515 superadas, 29 omitidas (28 requieren Oracle y 1, Terraform) y 0 fallidas.

Para las pruebas con Oracle, copie `.env.oracle.example` a `.env.oracle`, levante el contenedor de `infra/oracle/compose.yml` y active `RUN_ORACLE_TESTS=1` solo mientras ese Oracle desechable esté encendido. **No las ejecute contra una base con datos que importen.**

## 11. Despliegue e infraestructura

La aplicación corre en una máquina virtual de Azure con Docker. El archivo `infra/production/compose.yml` define Caddy (HTTPS), la API y Oracle Free. La base interna y los datos de Oracle usan volúmenes.

| Workflow | Qué hace |
| --- | --- |
| `tests.yml` | Pruebas automáticas. |
| `docs.yml` y `docs-generate.yml` | Revisan y generan la documentación. |
| `pages.yml` | Construye y publica el sitio de documentación técnica. |
| `db-objects.yml` | Comprueba las migraciones de Alembic y los objetos de Liquibase. |
| `sql-checks.yml` | Ejecuta con la CLI las comprobaciones de un Excel contra un Oracle desechable. |
| `infra.yml` | Terraform: validar, planificar y aplicar. Aplicar exige escribir `APPLY`. |
| `release.yml` | Prueba, construye y publica la imagen en GHCR. |
| `deploy.yml` | Despliega por SSH, comprueba `/health` y revierte la imagen si falla. |
| `backup.yml` | Copia la base interna, la verifica y la guarda en Azure Storage. Se puede lanzar a mano; la ejecución diaria solo actúa si la variable `BACKUP_SCHEDULE_ENABLED` vale `true`. |

Revertir la imagen **no** revierte la base interna: si una versión aplicó migraciones, revise el [manual de operación](operacion-fase3.md).

**Alcance de Terraform:** gestiona el almacenamiento de las copias, su política de retención y un presupuesto opcional sobre la máquina existente, que solo lee. El código puede definir una máquina nueva (`create_new_vm`, con confirmación explícita), pero la máquina actual no se creó con él.

## 12. Documentación generada

```bash
python scripts/docs/gen_docs.py          # genera diagramas, diccionario y referencia
python scripts/docs/gen_docs.py --check  # comprueba que estén al día
```

Los manuales de usuario y técnico se escriben a mano y se publican junto con la documentación generada.

## 13. Copias de seguridad y restauración

El procedimiento y la verificación de las copias están en [Respaldo y Restauración](respaldo-restauracion.md). Una copia puntual desde el servidor:

```bash
docker cp framework_api_prod:/data/framework_interno.db framework_interno_backup.db
```

Esa copia contiene datos del sistema: guárdela en un lugar seguro y no la suba al repositorio. Para un respaldo consistente con la aplicación en uso, siga el procedimiento del documento enlazado.

## 14. Problemas frecuentes

| Problema | Qué revisar |
| --- | --- |
| La web no responde | Que la máquina virtual esté encendida y que `/health` devuelva `"status":"ok"`. |
| `ORA-01017` | Usuario o contraseña de Oracle. No reintente muchas veces: la cuenta puede bloquearse. |
| `cannot connect to database` | Servidor, puerto y que Oracle sea accesible desde donde se ejecuta. El Oracle de la demostración no está expuesto a internet. |
| La extensión no encuentra el proyecto | Abra la carpeta raíz del repositorio o configure `frameworkSql.appPath`. |
| Código de salida 3 en la CLI | Proyecto o suite inexistente, falta la contraseña o un argumento. |

## 15. Empaquetado seguro

```bash
python scripts/build_clean_zip.py
```

Crea un `.zip` del código sin bases locales, entornos virtuales, secretos ni la carpeta de Git.
