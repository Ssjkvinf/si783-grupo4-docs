# Re-ejecución de P17, P23 y P33 (v1.0.2)

**Ejecutado por:** Gerald Zevallos Pinto · 14 de noviembre de 2026 · cuenta `admin`
**Dónde:** aplicación desplegada en Azure (`https://frameworksql-upt.westus3.cloudapp.azure.com/ui/`)
**Conexión:** «Demo Oracle Azure» (ambiente TEST), proyecto «Proyecto general»
**Documento completo:** [Pruebas_de_Sistemita.docx](Pruebas_de_Sistemita.docx) (34 pruebas; resultados actualizados)

| # | Prueba | 1 de noviembre | 14 de noviembre (v1.0.2) |
|---|--------|----------------|--------------------------|
| P17 | Analizar FRAMEWORK_TEST_ITEMS → «Guardar y ejecutar» | FALLA (tabla vacía, 0 reglas) | **OK**: 5 reglas propuestas; la suite «Calidad de FRAMEWORK_TEST_ITEMS» dio 3 de 3 PASS |
| P23 | Borrar un caso con historial | FALLA (se borraba) | **OK**: caso nuevo ejecutado (registro #97, PASS); al eliminarlo se rechaza y el caso sigue |
| P33 | Demostración guiada | OK (6 de 11) | **OK**: 11 de 11 como se esperaba |

**Total:** 34 de 34 pruebas OK (el 1 de noviembre fueron 32 OK y 2 FALLA).

## Evidencias

| Prueba | Captura |
|---|---|
| P33 · Demostración guiada 11 de 11 | [capturas/P33-demostracion-11-de-11.jpg](capturas/P33-demostracion-11-de-11.jpg) |
| P17 · Análisis de la tabla | [capturas/P17-1-analisis.jpg](capturas/P17-1-analisis.jpg) |
| P17 · Suite 3 de 3 PASS | [capturas/P17-2-suite-3-de-3-PASS.jpg](capturas/P17-2-suite-3-de-3-PASS.jpg) |
| P23 · Ejecución del caso nuevo | [capturas/P23-1-ejecucion-registro-97.jpg](capturas/P23-1-ejecucion-registro-97.jpg) |
| P23 · Confirmación de borrado | [capturas/P23-2-confirmacion.jpg](capturas/P23-2-confirmacion.jpg) |
| P23 · Borrado rechazado | [capturas/P23-3-rechazo.jpg](capturas/P23-3-rechazo.jpg) |

Las capturas no muestran contraseñas: el campo de contraseña está tapado o fuera del recorte.

## Hallazgo nuevo: una contraseña equivocada bloquea la cuenta de Oracle

Al empezar, la contraseña de Oracle escrita no era la vigente. La Demostración guiada lanzó igual sus 11 comprobaciones (todas `ORA-01017`) y, al repetirla, Oracle ya respondía `ORA-28000: The account is locked`: la cuenta `FRAMEWORK_TEST` se bloquea tras 10 intentos fallidos y la demostración hace unas 10 conexiones seguidas. El DROP se siguió rechazando antes de llegar a Oracle.

Desbloqueo en la VM (no hay que escribir contraseñas: usa las variables del contenedor):

```bash
docker exec framework_oracle_prod bash -c 'sqlplus -s "sys/${ORACLE_PWD}@//localhost:1521/FREEPDB1 as sysdba" <<EOF
ALTER USER FRAMEWORK_TEST ACCOUNT UNLOCK;
EXIT;
EOF'
```

**Mejora sugerida:** que la Demostración guiada y las suites se detengan en el primer `ORA-01017` u `ORA-28000` y muestren «Revise la contraseña», en lugar de seguir intentando.
