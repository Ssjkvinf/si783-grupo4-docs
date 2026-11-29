# Framework de pruebas de base de datos SQL

Repositorio académico del proyecto de **Base de Datos 2** de la Universidad Privada de Tacna. Contiene los formatos de entrega y el código de un framework web para definir, ejecutar y registrar pruebas sobre bases de datos SQL. **Oracle Database Free** es el motor objetivo del alcance actual.

## ¿Qué hace el sistema?

El usuario inicia sesión, selecciona un proyecto, configura un perfil de conexión Oracle, crea casos de prueba con una sentencia SQL y una condición esperada, los agrupa opcionalmente en suites y consulta el resultado y el historial de cada ejecución.

| Módulo | Función |
| --- | --- |
| Proyectos | Organizar conexiones, casos y suites por proyecto. |
| Conexiones Oracle | Registrar el perfil y comprobar la conexión; la contraseña se solicita al probar o ejecutar y no se guarda en la base interna. |
| Casos de prueba | Definir SQL y validaciones `ROW_COUNT` o `EXISTS`. |
| Suites | Agrupar y ejecutar casos relacionados. |
| Ejecución | Comparar el resultado esperado con el obtenido y registrar `PASS`, `FAIL` o `ERROR`. |
| Historial | Consultar ejecuciones y sus evidencias. |

Las reglas del motor dependen del ambiente asignado al perfil: `TEST` permite pruebas DML con rollback; `STAGING` exige confirmación para DML y también aplica rollback; `PRODUCTION` admite solo consultas `SELECT`. El motor bloquea DDL y sentencias múltiples. Para conectar una base de producción se debe usar, además, una cuenta Oracle con permisos de solo lectura.

## Organización del repositorio

```text
.
├── README.md                  # Presentación y acceso al proyecto
├── FD0x_…_FrameworkSQL.pdf   # PDF vigentes de FD01 a FD06
├── entregables/              # Documentos por unidad (Word y PDF)
├── framework-pruebas-sql/    # Aplicación y pruebas
│   ├── app/                  # API, servicios, modelos y motor SQL
│   ├── frontend/             # HTML, CSS y JavaScript
│   ├── alembic/              # Migraciones de la base interna
│   ├── infra/                # Configuración Docker
│   ├── tests/                # Pruebas automatizadas
│   └── docs/                 # Manuales y documentación técnica
└── media/                    # Recursos de los entregables
```

La [guía técnica del sistema](framework-pruebas-sql/README.md) contiene el detalle de instalación local, módulos y pruebas. Los documentos `FD01` a `FD06` corresponden a factibilidad, visión, requisitos, arquitectura, proyecto final y propuesta, respectivamente; cada documento debe revisarse contra la versión del sistema entregada. Las versiones vigentes en Word y PDF, junto con el Diccionario de Datos y el Estándar de Programación, están en [`entregables/unidad-3/`](entregables/unidad-3/).

## Tecnologías y arquitectura

- **Interfaz:** HTML, CSS, JavaScript y Bootstrap, servidos por FastAPI en `/ui/`.
- **API:** Python, FastAPI y Uvicorn; rutas funcionales bajo `/api/`.
- **Datos internos:** SQLite mediante SQLAlchemy y migraciones Alembic.
- **Motor objetivo:** Oracle Database Free mediante `oracledb`.
- **Validación y pruebas:** `sqlparse` y Pytest.
- **Infraestructura:** máquina virtual Azure con Ubuntu, Docker Compose para la API y Oracle, y Caddy como proxy HTTPS configurado en el servidor.

```mermaid
flowchart TD
    U["Usuario"] -->|HTTPS| C["Caddy en la VM Azure"]
    C --> A["FastAPI: interfaz y API"]
    A --> S["SQLite: datos e historial"]
    A --> O["Oracle Free: base objetivo"]
```

SQLite conserva los datos propios del framework. Oracle es la base sobre la que se ejecutan las pruebas SQL. Caddy termina la conexión HTTPS y dirige las solicitudes a la API. **Aclaración (Fase 5):** el `compose.yml` versionado en `framework-pruebas-sql/infra/production/` define tres servicios (`caddy`, `api`, `oracle_db`); el equipo informa que en el servidor descrito abajo Caddy se administra aparte. Cuál de las dos configuraciones corre hoy en la VM **no se verificó** (no se consultó Azure).

## Aplicación desplegada

- **URL pública:** <https://frameworksql-upt.westus3.cloudapp.azure.com/ui/> (estado de la aplicación: <https://frameworksql-upt.westus3.cloudapp.azure.com/health>)
- **Infraestructura utilizada:** VM de Microsoft Azure, Ubuntu Server, contenedores Docker para FastAPI y Oracle, y Caddy para HTTPS.
- **Servicios definidos en el `compose.yml` versionado:** `caddy`, `api` (contenedor `framework_api_prod`) y `oracle_db` (contenedor `framework_oracle_prod`). Según el equipo, en el servidor Caddy se administra por separado (no verificado).

La disponibilidad de la URL depende del estado de la VM, el DNS y los servicios. La validación integral desde otra computadora o red y sus capturas deben quedar registradas como evidencia del equipo; este README no sustituye esa prueba.

## Enlaces de evidencia

Todo lo que sigue se genera o se ejecuta con GitHub Actions; cada enlace lleva a la ejecución real.

| Qué | Enlace |
| --- | --- |
| Aplicación en la nube (Azure) | <https://frameworksql-upt.westus3.cloudapp.azure.com/ui/> |
| Documentación técnica en GitHub Pages (clases, métodos y propiedades, diccionario de datos y diagramas) | <https://ssjkvinf.github.io/si783-grupo4-docs/> |
| Workflow que genera y publica esa documentación | <https://github.com/Ssjkvinf/si783-grupo4-docs/actions/workflows/pages.yml> |
| Release de la aplicación (imagen en GHCR) y despliegue | [Releases](https://github.com/UPT-FAING-EPIS/si783-2026-ii-si783-2026-ii-proyecto-group-4/releases) · [workflow `release.yml`](https://github.com/UPT-FAING-EPIS/si783-2026-ii-si783-2026-ii-proyecto-group-4/actions/workflows/release.yml) |
| Infraestructura con Terraform (plan, pruebas y costos) | [workflow `infra.yml`](https://github.com/UPT-FAING-EPIS/si783-2026-ii-si783-2026-ii-proyecto-group-4/actions/workflows/infra.yml) |
| Objetos de base de datos (Alembic y Liquibase) | [workflow `db-objects.yml`](https://github.com/UPT-FAING-EPIS/si783-2026-ii-si783-2026-ii-proyecto-group-4/actions/workflows/db-objects.yml) |
| Copias de seguridad y restauración | [workflow `backup.yml`](https://github.com/UPT-FAING-EPIS/si783-2026-ii-si783-2026-ii-proyecto-group-4/actions/workflows/backup.yml) |
| Documentación generada (README, diccionario, diagramas) | [workflow `docs-generate.yml`](https://github.com/UPT-FAING-EPIS/si783-2026-ii-si783-2026-ii-proyecto-group-4/actions/workflows/docs-generate.yml) |
| Integración con Visual Studio Code | Extensión [«Framework SQL QA» en el Marketplace](https://marketplace.visualstudio.com/items?itemName=si783-grupo4.framework-sql-qa) (código en [`vscode-extension/`](vscode-extension/)), [`.vscode/tasks.json`](.vscode/tasks.json) y el [skill](.claude/skills/comprobaciones-sql/SKILL.md) |
| Integración con GitHub Actions, Excel y CLI | [`framework-pruebas-sql/docs/integraciones-fase4.md`](framework-pruebas-sql/docs/integraciones-fase4.md) |

**Nota sobre GitHub Pages:** el repositorio de la organización no permite activar Pages a las cuentas del equipo (se requiere un permiso de administrador y el workflow termina con el error 404 «Pages no habilitado»). Para demostrar que el flujo funciona, la documentación se publica desde una **copia espejo** del repositorio en la cuenta personal de uno de los integrantes. El contenido y el workflow (`pages.yml`) son los mismos.

### Configuración y operación en el servidor

La configuración de Docker está en [`framework-pruebas-sql/infra/production/`](framework-pruebas-sql/infra/production/). En una VM ya preparada, y **desde ese directorio**, los servicios de aplicación y Oracle se consultan con:

```bash
docker compose --env-file .env.production ps
docker compose --env-file .env.production logs --tail=100 api oracle_db
```

Para reconstruir y levantar esos dos servicios después de una actualización aprobada:

```bash
docker compose --env-file .env.production up -d --build
```

Con el `compose.yml` versionado este comando también levantaría el servicio `caddy`; si en el servidor Caddy ya se administra aparte, no use el comando sin revisar antes puertos 80/443. Los valores reales se conservan en `.env.production` **solo en el servidor**, fuera del control de versiones. Consulte la [guía de producción](framework-pruebas-sql/infra/production/README.md) y verifique los servicios, el proxy y las migraciones antes de operar el despliegue. No publique credenciales, archivos `.env.production`, claves SSH ni la base SQLite.

## Comprobación local del código

Para ejecutar las pruebas automatizadas que no requieren Oracle, desde la raíz de este repositorio:

```bash
cd framework-pruebas-sql
python -m venv venv
```

Active el entorno virtual según su sistema:

```powershell
# Windows PowerShell
.\venv\Scripts\Activate.ps1
```

```bash
# Linux o macOS
source venv/bin/activate
```

Luego instale las dependencias y ejecute las pruebas base:

```bash
python -m pip install -r requirements.txt
python -m pytest -q -m "not oracle_integration"
```

Las pruebas marcadas `oracle_integration` requieren una instancia Oracle y configuración adicional; consulte la [guía del framework](framework-pruebas-sql/README.md). Para usar la aplicación localmente, siga la [instalación local](framework-pruebas-sql/docs/instalacion-local.md). No abra `frontend/index.html` con `file://`: la interfaz se sirve desde FastAPI en `/ui/`.

## Documentación del proyecto

- [README técnico del framework](framework-pruebas-sql/README.md)
- [Arquitectura](framework-pruebas-sql/docs/arquitectura.md)
- [Manual de usuario](framework-pruebas-sql/docs/manual-usuario.md)
- [Manual técnico](framework-pruebas-sql/docs/manual-tecnico.md)
- [Instalación local](framework-pruebas-sql/docs/instalacion-local.md)
- [Despliegue Docker](framework-pruebas-sql/docs/despliegue.md)
- [Configuración de producción](framework-pruebas-sql/infra/production/README.md)

Los documentos académicos de propuesta, factibilidad, visión, SRS y SAD deben describir los módulos y la arquitectura que efectivamente se entregan. Las capturas de acceso público, contenedores, ejecución SQL e historial sirven como evidencia de la sustentación.
