# Documentos de la Unidad III

Documentos del proyecto **Framework de pruebas SQL** para el curso Base de Datos II (docente: Ing. Patrick José Cuadros Quiroga). Autores: Kevin Elvis Hinojosa Calloapaza y Gerald Zevallos Pinto. Cada documento está en Word (`.docx`, editable) y en PDF. Las versiones de la Unidad II se conservan en [`../unidad-2/`](../unidad-2/).

| Documento | Versión | Archivo | Cambio en la Unidad III |
|---|---|---|---|
| FD06 · Propuesta del Proyecto | 2.2 | [docx](FD06-EPIS-Propuesta_del_Proyecto.docx) · [pdf](FD06-EPIS-Propuesta_del_Proyecto.pdf) | Propuesta de precios, historial y extensión publicada |
| FD01 · Informe de Factibilidad | 2.2 | [docx](FD01-EPIS-Informe_de_Factibilidad.docx) · [pdf](FD01-EPIS-Informe_de_Factibilidad.pdf) | Modelo de precios y cifras de las pruebas locales |
| FD02 · Documento de Visión | 2.2 | [docx](FD02-EPIS-Informe_Vision.docx) · [pdf](FD02-EPIS-Informe_Vision.pdf) | Planes y precios (4.4) y extensión publicada |
| FD03 · Especificación de Requerimientos (SRS) | 2.2 | [docx](FD03-EPIS-Informe_Especificacion_Requerimientos.docx) · [pdf](FD03-EPIS-Informe_Especificacion_Requerimientos.pdf) | Secciones de empresa de la plantilla (con organigrama), historial y extensión |
| FD04 · Arquitectura de Software (SAD) | 2.2 | [docx](FD04-EPIS-Informe_SAD.docx) · [pdf](FD04-EPIS-Informe_SAD.pdf) | Operaciones de la API, historial, extensión y pruebas |
| FD05 · Informe Final | 1.2 | [docx](FD05-EPIS-Informe_Final.docx) · [pdf](FD05-EPIS-Informe_Final.pdf) | Precios de venta, extensión publicada, historial y cifras de pruebas |
| Diccionario de Datos | 1.0 | [docx](Diccionario_de_Datos.docx) · [pdf](Diccionario_de_Datos.pdf) | Sin cambios |
| Estándar de Programación | 1.0 | [docx](Estandar_de_Programacion.docx) · [pdf](Estandar_de_Programacion.pdf) | Sin cambios |
| Presentación (16 diapositivas) | — | [pptx](Framework_Pruebas_SQL_Expo.pptx) · [pdf](Framework_Pruebas_SQL_Expo.pdf) | Diapositiva 12: CLI y Marketplace |

**Estado comprobado el 29‑nov‑2026:**

- **Pruebas automáticas en local, sin Oracle:** 544 pruebas en 41 archivos: 515 superadas, 29 omitidas (28 requieren un Oracle real y 1, Terraform) y 0 fallidas.
- **Último release (v1.0.2, 14‑nov‑2026):** 510 superadas, 2 omitidas y 0 fallidas.
- **Código:** 53 operaciones HTTP (52 en `/api` y `/health`), 8 tablas en la base interna, 6 migraciones y 10 workflows.
- **Documentación generada:** `gen_docs.py --check` informa 54 archivos al día.
- **Extensión de VS Code:** [«Framework SQL QA» 1.1.0 en el Marketplace](https://marketplace.visualstudio.com/items?itemName=si783-grupo4.framework-sql-qa).
- **Documentación técnica:** <https://ssjkvinf.github.io/si783-grupo4-docs/> (copia espejo).

**Precios:** son una propuesta calculada a partir de los costos del FD01; no hay ventas ni se validaron con clientes. «SQL QA Soluciones» es un emprendimiento propuesto, no constituido.

**Pendiente:** el objetivo OS‑5 (tiempo hasta el primer resultado, medido con personas) sigue sin medir. Los videos que pide la Unidad III no forman parte de esta carpeta.
