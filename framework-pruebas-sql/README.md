# Framework de pruebas SQL

## 1. Nombre Oficial
**Framework de pruebas SQL: aplicación web para repetir comprobaciones sobre bases de datos Oracle y conservar su evidencia de ejecución**

## 2. Objetivo
El objetivo del sistema es permitir definir, ejecutar, validar y registrar pruebas automáticas sobre bases de datos SQL relacionales (con Oracle como motor objetivo para el MVP), aplicando `ROLLBACK` a las operaciones de datos permitidas (un control con límites, no una garantía universal) y conservando la evidencia de cada ejecución.

## 3. Tecnologías
- **Lenguaje:** Python 3.x
- **API Web:** FastAPI + Uvicorn
- **ORM y Persistencia Interna:** SQLAlchemy + SQLite (`framework_interno.db`)
- **Conector Objetivo:** `oracledb` (Modo Thin)
- **Analizador SQL:** `sqlparse`
- **Pruebas y Mocks:** Pytest + FastAPI TestClient (`httpx2`)
- **Frontend:** Vanilla HTML, CSS (Bootstrap 5) y JavaScript

## 4. Arquitectura Actual
El sistema sigue una arquitectura modular y desacoplada por capas:
- **Frontend**: Interfaz web modular e integrada en `/ui/`. Incluye paneles de proyectos, conexiones, casos de prueba, ejecución de suites e historial con soporte móvil. Todos los endpoints funcionales comienzan con `/api`.
- **API (Controladores / Routers)**: Endpoints REST v2 (`/api/projects`, `/api/connections`, `/api/test-cases`, `/api/suites`, `/api/history`, `/api/execute`, `/api/rules`, `/api/analysis`, `/api/demo`, `/api/usage`, `/api/excel`) y de acceso (`/api/login`, `/api/logout`, `/api/register`, `/api/me`, `/api/users`).
- **Seguridad del acceso** (`app/security/auth.py`, `app/security/acceso.py`): usuarios con rol `ADMIN` o `TESTER`, contraseñas con hash PBKDF2, sesión firmada con caducidad, límite de intentos. Detalle en `docs/seguridad.md`.
- **Core & Persistencia**: Gestión de sesión y contexto de base de datos SQLite interna (`framework_interno.db`) con soporte de claves foráneas `PRAGMA foreign_keys = ON;` y migraciones con **Alembic**.
- **Services (Capa de Servicios Centralizada)**:
  - `ExecutionService`: Orquestación centralizada de ejecuciones (individuales y por suite), selección de estrategia de validación (`ROW_COUNT`, `SCALAR_VALUE` y `EXISTS`), formateo seguro de evidencias y registro en historial (con «ejecutado por»).
  - `validacion_auto`: decide la comparación a partir de la consulta y del valor esperado (la persona no tiene que elegirla).
  - `rule_templates` y `analisis_tabla`: asistente de reglas y «Analizar una tabla» (reglas propuestas desde el diccionario de datos de Oracle y el estado actual de los datos).
  - `comparacion` y `reporte_corrida`: comparación con la ejecución anterior, corridas de una suite y reporte HTML descargable.
  - `ProjectService`: Inicialización transparente del proyecto predeterminado ("Proyecto general", ID=1).
- **Engine (Motor SQL y Validación)**:
  - `TargetDatabaseExecutor`: Administración de conexiones Oracle (o simuladas en pruebas), validación estricta de sentencias (bloqueo de DDL/comandos peligrosos y múltiples sentencias) y aplicación de `ROLLBACK` obligatorio.
  - `ValidationContext` / `RowCountValidation` / `ScalarValueValidation` / `ExistenceValidation`: Patrón Strategy para la comparación de resultados esperados vs. obtenidos.
- **Models**: Esquemas Pydantic v2 con validación estricta de tipos de datos y modelos ORM de SQLAlchemy.

## 5. Requisitos de Sistema
- Python 3.11 (versión con la que se ejecutaron las pruebas locales). La imagen Docker y GitHub Actions usan 3.12, que **no se probó en local**; otras versiones no se comprobaron
- Pip (Administrador de paquetes de Python)
- Git

## 6. Creación del Entorno Virtual
```bash
# Crear el entorno virtual
python -m venv venv

# Activar el entorno virtual (Linux/macOS)
source venv/bin/activate

# Activar el entorno virtual (Windows PowerShell)
.\venv\Scripts\Activate.ps1
```

## 7. Instalación de Dependencias y Migraciones
```bash
pip install -r requirements.txt

# Aplicar migraciones de la base de datos interna SQLite
alembic upgrade head
```

## 8. Ejecución del Backend
```bash
uvicorn app.main:app --reload
```
La documentación interactiva estará disponible en: `http://127.0.0.1:8000/docs`

## 9. Ejecución del Frontend
El frontend se sirve desde la misma aplicación FastAPI. Después de iniciar Uvicorn, abre:

```text
http://127.0.0.1:8000/ui/
```

No abras `frontend/index.html` mediante `file://`, porque el flujo oficial utiliza el mismo origen del backend y la ruta relativa `/api`.

## 10. Ejecución de Pruebas Automáticas (Pytest)
```bash
pytest -v
```
*Nota: Las pruebas automáticas corren sobre una base de datos SQLite en memoria aislada (`:memory:`) sin alterar `framework_interno.db` ni requerir una conexión Oracle real.*
Resultado local del 29‑nov‑2026, sin Oracle: 544 pruebas, 515 superadas, 29 omitidas (28 requieren un Oracle real y 1, Terraform) y 0 fallidas. Las pruebas con Oracle se ejecutaron contra un Oracle Free local desechable el 18‑oct‑2026 (23 superadas) y el 26‑oct‑2026 (28 superadas, incluidas las de usuarios, análisis de tablas y comparación). El detalle está en el informe final, `entregables/unidad-3/`. La contraseña se solicita únicamente al probar o ejecutar y nunca se persiste. Para entornos de Producción, el sistema aplica una estricta política de solo lectura (SELECT).

## 11. Uso del Archivo `.env.example`
Copia la plantilla de variables de entorno y ajusta los valores locales si es necesario:
```bash
cp .env.example .env
```
Contenido de muestra:
- `FRAMEWORK_DB_URL`: Ruta o URL de la base de datos interna.
- `CORS_ORIGINS`: Lista de orígenes web permitidos.

Los datos del perfil Oracle se registran desde la interfaz. La contraseña se solicita únicamente al probar o ejecutar y no se guarda en `.env` ni en SQLite.

## 12. Funcionalidades Implementadas
- [x] **Gestión de Proyectos (CRUD):** Creación, lectura, actualización y eliminación de proyectos. Prevención de eliminación si existen dependencias.
- [x] **Perfiles de Conexión (CRUD sin contraseñas):** Configuración de hosts, puertos, usernames y service names. Las contraseñas NO se almacenan en SQLite (ni en texto plano ni cifradas).
- [x] **Prueba de Conexión:** Endpoint `/api/connections/{id}/test` para validar credenciales sin guardar la contraseña.
- [x] **Casos de Prueba con validation_type:** `ROW_COUNT` (cantidad de filas), `SCALAR_VALUE` (valor que devuelve la consulta, p. ej. un `COUNT`) y `EXISTS` (devuelve filas sí/no), con **comparación automática** por defecto.
- [x] **Suites de Pruebas:** Agrupación de casos pertenecientes al mismo proyecto con validaciones de integridad (mismo proyecto, sin duplicados).
- [x] **Motor de Ejecución Centralizado y Seguridad por Entornos:** Motor SQL robusto con analizador `sqlparse`. Bloquea DDL y sentencias múltiples. Aplica reglas estrictas según entorno (`TEST`, `STAGING`, `PRODUCTION`), requiriendo confirmación para DML en preproducción y bloqueándolo absolutamente en producción (donde además se enmascaran los datos en el historial).
- [x] **Historial Completo y Trazabilidad:** Registro persistente de ejecuciones (`ExecutionHistory`) incluyendo detalles técnicos. Límite configurable de `MAX_RESULT_ROWS` y `ORACLE_CALL_TIMEOUT_MS`.
- [x] **Consultas con Filtros y Paginación:** Búsqueda en historial por `project_id`, `test_case_id`, `suite_id` y `status`.
- [x] **Migraciones Alembic:** Control de versiones de esquema de base de datos SQLite con soporte para SQLite batch mode (`render_as_batch=True`).
- [x] **Aislamiento Total en Pruebas:** Pytest 100% aislado en memoria (`:memory:`), sin modificar `framework_interno.db`.
- [x] **Usuarios y roles:** cuentas individuales `ADMIN`/`TESTER`, solicitud de cuenta con aprobación del administrador, «ejecutado por» en cada ejecución.
- [x] **Asistente de reglas y Analizar una tabla:** reglas de calidad sin escribir SQL; propuestas a partir de la estructura y los datos de una tabla, guardables como suite.
- [x] **Comparación con la ejecución anterior y reportes:** «antes pasaba y ahora no» por caso, tendencia de las últimas corridas por suite, reporte HTML y Excel por corrida.
- [x] **Demostración guiada:** reglas, FAIL/ERROR de ejemplo, INSERT revertido y DROP rechazado en menos de un minuto.

## 13. Capacidades de Despliegue
- [x] Validación Oracle Real: Ejecución comprobada contra Oracle Free en un contenedor Docker local desechable (18‑oct‑2026 y 26‑oct‑2026; la imagen Docker de la aplicación también se probó contra ese Oracle).
- [x] Producción y despliegue: variables, almacenamiento persistente, acceso protegido y aplicación desplegada en una máquina virtual de Azure.

## 14. Advertencia de Seguridad
> [!CAUTION]
> **POLÍTICA PARA ENTORNOS DE PRODUCCIÓN:**
> El framework puede conectarse a entornos de producción exclusivamente bajo la clasificación `PRODUCTION`. En este modo, el sistema bloquea cualquier sentencia DML/DDL y enmascara los datos reales (filas ocultas, solo conteos visibles). Adicionalmente, el perfil de conexión debe estar configurado obligatoriamente con un usuario Oracle exclusivo que tenga **únicamente permisos de lectura (SELECT)** sobre las tablas necesarias.

## 15. Explicación del Mecanismo de Rollback
Las pruebas que modifican datos (`INSERT`, `UPDATE`, `DELETE`) deben ejecutarse sin dejar datos residuales en la base de datos objetivo.
El flujo de ejecución es:
1. Se abre la conexión y se desactiva `autocommit` (`autocommit = False`).
2. Se ejecuta la sentencia DML dentro de la transacción.
3. Se captura el número de filas afectadas (`cursor.rowcount`).
4. Se ejecuta de forma inmediata y obligatoria `connection.rollback()`.
5. Se verifica si el `rollback` fue aplicado exitosamente (`rollback_applied = True`).
6. Si el `rollback` falla, la prueba es marcada automáticamente como `FAIL/ERROR` (`success = False`).
7. **Nunca se ejecuta `COMMIT`.**

## 16. Estructura de Carpetas

```text
framework_pruebas_sql/
├── alembic/             # Control de versiones de esquemas de BD (Alembic)
├── app/                 # Backend REST API (FastAPI)
├── docs/                # Documentación técnica y manuales
├── frontend/
│   ├── index.html       # Estructura principal SPA
│   ├── app.js           # Coordinador principal
│   ├── css/             # Hojas de estilo
│   └── js/              # Javascript Modular
│       ├── core/        # Utilidades, estado y cliente HTTP
│       └── modulos/     # Funciones específicas de cada sección
├── infra/               # Infraestructura Docker y Compose
├── tests/               # Pruebas automáticas (Pytest + Mocks + TestClient)
├── framework_interno.db # Base de datos SQLite interna (desarrollo)
└── requirements.txt     # Lista de dependencias de Python
```

## 17. Documentación y Manuales

- [Referencia SRS y Arquitectura (SAD)](docs/referencia-srs-sad.md)
- [Arquitectura](docs/arquitectura.md)
- [Manual Técnico](docs/manual-tecnico.md)
- [Manual de Usuario](docs/manual-usuario.md)
- [Instalación Local](docs/instalacion-local.md)
- [Despliegue](docs/despliegue.md)
- [Operación de la Fase 3: infraestructura, copias, release y despliegue](docs/operacion-fase3.md)
- [Fase 4: dashboard de uso e integraciones (Excel, CLI, GitHub Actions)](docs/integraciones-fase4.md)

## 18. Estado Real del Despliegue
La aplicación está desplegada en Azure: <https://frameworksql-upt.westus3.cloudapp.azure.com/ui/> (estado: [`/health`](https://frameworksql-upt.westus3.cloudapp.azure.com/health)). Su disponibilidad depende de que la máquina virtual esté encendida.

GitHub Actions prueba cada cambio; el workflow `release.yml` publica la imagen en GHCR y `deploy.yml` la despliega por SSH, comprueba `/health` y vuelve a la imagen anterior si falla (ambos se lanzan de forma manual). La máquina virtual actual no se creó con Terraform: este gestiona los recursos de apoyo. Los detalles están en el [Manual Técnico](docs/manual-tecnico.md).

La extensión [«Framework SQL QA»](https://marketplace.visualstudio.com/items?itemName=si783-grupo4.framework-sql-qa) está publicada en el Marketplace de Visual Studio Code.

## 19. Oracle Database Free para Pruebas Locales

Para realizar pruebas DML completas con `ROLLBACK` contra un motor real, el proyecto ahora incluye configuración para Oracle Database Free mediante Docker.

### Requisitos
- Docker y Docker Compose
- Recursos suficientes (el contenedor de Oracle requiere aproximadamente 2GB de RAM)

### Configuración
1. Copie el archivo `.env.oracle.example` a `.env.oracle`.
2. Modifique las variables estableciendo contraseñas seguras para `ORACLE_PWD` y `FRAMEWORK_TEST_PASSWORD`.
3. Inicie Oracle localmente desde el directorio `infra/oracle`.
4. Espere el estado `healthy` del contenedor.
5. Establezca la variable de entorno `RUN_ORACLE_TESTS=1` solo para ejecutar integración real.
6. Ejecute por separado las pruebas normales y pruebas Oracle.
7. ¡Precaución! No comparta, no envíe al control de versiones ni comprima nunca su archivo `.env.oracle`.

### Comandos de Inicialización
```bash
# Iniciar la base de datos y esperar la inicialización
cd infra/oracle
docker compose up -d

# Ver los logs para confirmar que está lista ("DATABASE IS READY TO USE")
docker compose logs -f
```

El script de inicialización (`001_test_schema.sh`) crea automáticamente un usuario exclusivo llamado `FRAMEWORK_TEST` con permisos mínimos, y una tabla de ejemplo `FRAMEWORK_TEST_ITEMS` necesaria para la suite de integración.

### Solución de Errores Comunes
- **ORA-01017 (Invalid credential)**: Verifique que `.env.oracle` contiene `ORACLE_PWD` en lugar de `ORACLE_PASSWORD`, de acuerdo al estándar de la imagen oficial de Oracle.
- **Contenedor lento al iniciar**: Oracle Free toma de 1 a 3 minutos en iniciar los esquemas conectables (`FREEPDB1`). Utilice `docker ps` para ver si el estado cambió a `healthy`.

### Ejecutar las Pruebas de Integración Reales
Asegúrese de que el entorno contenga las variables del archivo `.env.oracle` (puede exportarlas o usar utilidades como `python-dotenv`). Las pruebas saltarán automáticamente si las credenciales de Oracle no están presentes. `tests/test_oracle_integration.py` lee `.env.oracle` por su cuenta: deje `RUN_ORACLE_TESTS=0` en ese archivo y active las pruebas a propósito (`$env:RUN_ORACLE_TESTS="1"` en PowerShell) solo cuando el Oracle desechable esté encendido.
```bash
pytest -v -m oracle_integration
```

## Resumen generado

<!-- GENERADO:inicio resumen -->
<!-- Bloque generado por scripts/docs/gen_docs.py; no editar a mano. -->

**Versión de la API:** 2.0.0 · **Operaciones HTTP documentadas (OpenAPI):** 56 · **Tablas de la base interna (SQLite):** 9 · **Archivos de prueba:** 42 · **Funciones `test_` (recuento estático; no prueba que pasen):** 416

| Grupo de endpoints | Rutas |
| --- | --- |
| Actividad y registros | 3 |
| Analizar una tabla | 2 |
| Asistente de reglas | 2 |
| Casos de Prueba | 5 |
| Escenario de demostración | 2 |
| Excel | 4 |
| Historial de Ejecuciones | 4 |
| Motor de Ejecución | 4 |
| Perfiles de Conexión | 6 |
| Proyectos | 5 |
| Salud | 1 |
| Suites de Pruebas | 7 |
| Uso del producto | 1 |
| Usuarios y acceso | 10 |

**Tablas de la base interna:** `activity_log`, `projects`, `users`, `connection_profiles`, `test_cases`, `test_suites`, `usage_events`, `execution_history`, `suite_test_case` (diccionario en [docs/generated/diccionario-datos.md](docs/generated/diccionario-datos.md)).

**Subcomandos de la CLI** (`python -m app.cli`): `export-excel`, `history`, `import-excel`, `init-db`, `run`.

**Documentación del repositorio:**

- [Arquitectura del Sistema](docs/arquitectura.md)
- [Propuesta de corrección de FD03 (SRS) y FD04 (SAD)](docs/correccion-fd03-fd04.md)
- [Demostración de la Fase 2: reglas sobre datos, suite repetible y evidencia](docs/demostracion-fase2.md)
- [Guion de demostración (5–8 min) y preguntas del jurado](docs/demostracion-sustentacion.md)
- [Despliegue (Docker)](docs/despliegue.md)
- [Estándar de programación](docs/estandar-programacion.md)
- [Evaluación del reto de integración](docs/evaluacion-reto-integracion.md)
- [Framework de pruebas SQL — documentación técnica](docs/index.md)
- [Instalación Local](docs/instalacion-local.md)
- [Fase 4: dashboard de uso e integraciones](docs/integraciones-fase4.md)
- [Manual Técnico](docs/manual-tecnico.md)
- [Manual de Usuario](docs/manual-usuario.md)
- [Matriz de Trazabilidad](docs/matriz-trazabilidad.md)
- [Manual operativo — Fase 3: infraestructura, base de datos, copias, release y despliegue](docs/operacion-fase3.md)
- [Título, problema y objetivos (versión corregida — Fases 1 y 5)](docs/problema-y-objetivos.md)
- [Protocolo para medir el «primer resultado» (antes y después)](docs/protocolo-usabilidad.md)
- [Publicación en GitHub: autoría, primer push, configuración y primeras ejecuciones](docs/publicacion-github.md)
- [Referencia SRS y SAD (Software Requirements & Architecture Document)](docs/referencia-srs-sad.md)
- [Respaldo y Restauración](docs/respaldo-restauracion.md)
- [Resumen de una página (para explicar el proyecto en 2 minutos)](docs/resumen-una-pagina.md)
- [Runbook de Azure — paso a paso](docs/runbook-azure.md)
- [Seguridad](docs/seguridad.md)
- [Tareas propuestas para Gerald](docs/tareas-gerald.md)
- [Verificación](docs/verificacion.md)

<!-- GENERADO:fin resumen -->
