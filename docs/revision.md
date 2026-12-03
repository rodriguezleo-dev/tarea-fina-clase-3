# Revisión

Lectura del contrato, de las vistas y de `solicitudes/tests.py`. No se ejecutó la suite, no se abrió `.env` ni la base, y no se consultó nada fuera del proyecto. Esta lectura no autoriza un despliegue.

El detalle ajeno no entra en los hallazgos. `detalle` consulta `solicitudes_autorizadas` y `test_cp23_detalle_ajeno` afirma 404.

## Hallazgos

### 1. Cierre por cualquier método

- Clasificación: Defecto confirmado
- Severidad: Alta
- Archivo y símbolo: `solicitudes/views.py`, `cerrar`
- Criterio afectado: CA-07
- Escenario: El dueño, con sesión, pide por GET el cierre de una solicitud abierta. El contrato exige que siga abierta y que solo un POST cierre.
- Evidencia: Antes de la corrección, `cerrar` no leía `request.method`. Tras encontrar la solicitud del usuario asignaba `CERRADA`, guardaba y redirigía.
- Comprobación: `test_cp28_get_del_dueno` entra como dueño, hace GET a `cerrar` y afirma que el estado sigue `abierta`. `test_cp30_put_del_dueno` repite el caso con PUT y token CSRF. No se volvieron a ejecutar en esta revisión. El mismo camino cubre DELETE, PATCH y HEAD.
- Corrección mínima: Aceptar solo POST y guardar únicamente en ese método.
- Seguimiento: el 2026-12-03 `cerrar` busca la solicitud del usuario y, si el método no es POST, responde 405 sin guardar. `test_cs05_metodos_distintos_de_post` afirma 405 en GET, PUT, PATCH, DELETE y HEAD.
- Prueba propuesta: Las dos pruebas ya escritas. Al cumplir el contrato pasan sin editar la afirmación.

### 2. El cierre repetido vuelve a avisar

- Clasificación: Defecto confirmado
- Severidad: Media
- Archivo y símbolo: `solicitudes/views.py`, `cerrar`
- Criterio afectado: CA-09
- Escenario: Un POST autorizado cierra la solicitud. Un segundo POST del dueño, con token, llega otra vez a la vista. La plantilla esconde el botón cuando el estado ya es `cerrada`; la ruta sigue aceptando el POST.
- Evidencia: Antes de la corrección, el primer cierre persistía y `messages.success` se ejecutaba también cuando el estado ya era `cerrada`.
- Comprobación: `test_cp36_segundo_cierre` cierra con POST y token, abre el listado para consumir el primer aviso, cierra otra vez y afirma que «Solicitud cerrada.» aparece 0 veces. `test_cp35_primer_cierre` afirma una sola aparición en el primer cierre. No se volvieron a ejecutar en esta revisión.
- Corrección mínima: Si la solicitud ya está cerrada, redirigir al detalle sin un aviso nuevo y sin volver a guardarla.
- Prueba propuesta: `test_cp36_segundo_cierre`, sin cambiar la afirmación.
- Seguimiento: el 2026-12-03 un segundo POST autorizado ya no guarda ni agrega el aviso. `test_cp36_segundo_cierre` y `test_cs08_repetir_no_actualiza` quedan en OK.

### 3. La matriz y la prueba de CP-04 no dicen lo mismo

- Clasificación: Mejora opcional
- Severidad: Baja
- Archivo y símbolo: `docs/matriz.md`, fila CP-04; `solicitudes/tests.py`, `test_cp04_cierre_post_anonimo`
- Criterio afectado: CA-01 y CA-08
- Escenario: Un anónimo envía POST al cierre, una vez con token CSRF y otra sin token.
- Evidencia: La matriz llama parcial al caso: con token, 302 y abierta; sin token, 403 y abierta. La prueba afirma esas dos respuestas como resultado esperado. CA-08 pide rechazar el POST sin token. No hay un fallo de producto en esa diferencia.
- Comprobación: Comparar la afirmación de estado 403 en `test_cp04_cierre_post_anonimo` con la fila CP-04 de la matriz.
- Corrección mínima: Actualizar la fila de la matriz para que cuente lo mismo que la suite.
- Seguimiento: el 2026-12-03 la fila CP-04 pasó a Cumple, con las dos ramas que afirma la prueba. Este punto de documentación quedó cerrado. El comportamiento del producto no cambió.
- Prueba propuesta: Ninguna prueba nueva. La afirmación de `test_cp04_cierre_post_anonimo` ya cubre las dos ramas.

### 4. El índice git no se comprobó

- Clasificación: Comprobación ausente. No es una filtración confirmada.
- Severidad: Baja
- Archivo y símbolo: `solicitudes/tests.py`, `test_cp44_indice_git`
- Criterio afectado: CA-12
- Escenario: Se quiere comprobar que el repositorio no incluye claves locales.
- Evidencia: Si no existe el directorio `.git`, la prueba se omite. La parte del índice queda sin resultado. `test_cp44_archivos` sí afirma que no hay `.env`, que existe `.env.example`, que `.gitignore` ignora `.env` y `*.sqlite3`, y que `settings.py` lee `DJANGO_SECRET_KEY` del entorno. Esta revisión no abrió `.env` ni la base. No hay evidencia, en esta lectura, de una clave dentro de un archivo.
- Comprobación: Leer `test_cp44_indice_git`. Con la carpeta sin `.git`, la prueba termina en omisión y no inspecciona un índice.
- Corrección mínima: Cuando exista un repositorio, comprobar el índice. Mientras no exista, la omisión no debe contarse como cumplimiento.
- Prueba propuesta: `test_cp44_indice_git`, sin convertir la ausencia de `.git` en un resultado verde.
