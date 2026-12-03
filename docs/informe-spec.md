# Informe de validación

## Spec revisada

`docs/specs/cierre-seguro.md`, SPEC-01. Objetivo: un usuario autenticado puede cerrar una solicitud propia y no puede cambiar una solicitud de otro usuario. Criterios comprobados: CS-01 a CS-08. Esta lectura no sustituye a CA-01 a CA-12 de `docs/requerimiento.md`.

## Entorno y ejecución

Entorno virtual del proyecto: `.\.venv\Scripts\python.exe`. `DJANGO_SECRET_KEY` ya estaba en el entorno de la sesión; no se mostró su valor. Para el proceso de pruebas se asignó `DJANGO_DEBUG=1`. No se cambió configuración del proyecto, no se instalaron dependencias y no se escribió la base de desarrollo.

Comando, desde la raíz del proyecto:

```
.\.venv\Scripts\python.exe manage.py test solicitudes.tests.PruebasDelContrato.test_cp02_detalle_anonimo solicitudes.tests.PruebasDelContrato.test_cp03_cierre_get_anonimo solicitudes.tests.PruebasDelContrato.test_cp04_cierre_post_anonimo solicitudes.tests.PruebasDelContrato.test_cp23_detalle_ajeno solicitudes.tests.PruebasDelContrato.test_cp24_post_ajeno solicitudes.tests.PruebasDelContrato.test_cp25_get_ajeno solicitudes.tests.PruebasDelContrato.test_cp26_detalle_propio solicitudes.tests.PruebasDelContrato.test_cp27_id_inexistente solicitudes.tests.PruebasDelContrato.test_cp28_get_del_dueno solicitudes.tests.PruebasDelContrato.test_cp29_post_del_dueno solicitudes.tests.PruebasDelContrato.test_cp30_put_del_dueno solicitudes.tests.PruebasDelContrato.test_cp33_cierre_sin_csrf solicitudes.tests.PruebasDelContrato.test_cp35_primer_cierre solicitudes.tests.PruebasDelContrato.test_cp36_segundo_cierre solicitudes.tests.PruebasDelContrato.test_cs05_metodos_distintos_de_post solicitudes.tests.PruebasDelContrato.test_cs08_repetir_no_actualiza -v 2
```

Resultado observado: 16 pruebas, 0,294 s, OK. La base de pruebas fue `file:memorydb_default?mode=memory&cache=shared` y Django la destruyó al terminar. El system check informó 0 problemas. No hubo bloqueo de entorno.

## Matriz

| Criterio | Código relacionado | Prueba | Estado | Evidencia |
|---|---|---|---|---|
| CS-01. Anónimo abre el detalle: 302 al login, con `next` de esa ruta | `detalle` con `login_required`; `LOGIN_URL = "login"`; rutas `accounts/login/` y `solicitudes/<int:pk>/` | `test_cp02_detalle_anonimo` | Verificado | OK. Afirma 302 y `Location` igual a `/accounts/login/?next=/solicitudes/<pk>/`. |
| CS-02. Anónimo pide el cierre, por GET o por POST con CSRF: 302 al login, con `next` del cierre, y el estado sigue igual | `cerrar` con `login_required` | `test_cp03_cierre_get_anonimo`, `test_cp04_cierre_post_anonimo` | Parcial | Ambas OK. El GET afirma 302 y estado `abierta`. El POST con token afirma 302 y estado `abierta`. Ninguna afirma `Location` ni el `next` de `/solicitudes/<pk>/cerrar/`. |
| CS-03. El dueño abre su detalle: 200 y la página muestra el título | `detalle`; `templates/solicitudes/detalle.html` muestra `{{ solicitud.titulo }}` | `test_cp26_detalle_propio` | Verificado | OK. Afirma 200 y que el cuerpo contiene el título `Propia` de esa solicitud. |
| CS-04. Con sesión, detalle o cierre de una ajena, o un id inexistente: 404 y el estado sigue igual | `detalle` y `cerrar` usan `get_object_or_404(solicitudes_autorizadas(...), pk=pk)` antes de mirar el método | `test_cp23_detalle_ajeno`, `test_cp24_post_ajeno`, `test_cp25_get_ajeno`, `test_cp27_id_inexistente` | Parcial | Las cuatro OK. Detalle ajeno: 404, sin lectura posterior del estado. POST ajeno: 404 y `abierta`. GET ajeno: 404 y `abierta`. Id 999999: GET del detalle y GET del cierre en 404. El POST de cierre de un id inexistente no tiene afirmación. |
| CS-05. El dueño cierra con GET, PUT, PATCH, DELETE o HEAD: 405 y el estado sigue `abierta` | `cerrar` devuelve `HttpResponseNotAllowed(["POST"])` si el método no es POST | `test_cs05_metodos_distintos_de_post`; además `test_cp28_get_del_dueno` y `test_cp30_put_del_dueno` | Verificado | `test_cs05` OK: cada uno de los cinco métodos afirma 405 y estado `abierta`. CP-28 y CP-30 también OK; solo afirman que el estado sigue `abierta` en GET y PUT. |
| CS-06. POST del dueño con CSRF, partiendo de `abierta`: el registro queda `cerrada` y la respuesta es 302 al detalle | `cerrar` guarda `estado` si está `abierta` y luego `redirect("detalle", pk=pk)` | `test_cp29_post_del_dueno`, `test_cp35_primer_cierre` | Parcial | Ambas OK. Afirman que el estado queda `cerrada`. CP-29 acepta 302 o 200 y no lee `Location`. CP-35 sigue la redirección, así que su estado HTTP final es el de la página de destino. Esta corrida no dejó observado un 302 al detalle en el primer cierre. |
| CS-07. POST de cierre sin CSRF: 403 y el estado sigue igual. El orden de la spec lo exige también para un tercero | Middleware CSRF; la vista no se alcanza si el token falta | `test_cp33_cierre_sin_csrf`; el segundo POST de `test_cp04_cierre_post_anonimo` | Parcial | Ambas OK. El dueño, con CSRF exigido y cuerpo vacío: 403 y `abierta`. El anónimo, sin token: 403 y `abierta`. No hay una prueba con sesión de un tercero, CSRF exigido y POST sin token. |
| CS-08. El dueño repite el POST con CSRF: sigue `cerrada`, no hay otro `UPDATE` de la solicitud y el aviso aparece 0 veces | `cerrar` solo guarda y llama a `messages.success` si el estado es `abierta` | `test_cp36_segundo_cierre`, `test_cs08_repetir_no_actualiza` | Verificado | Ambas OK. CP-36 afirma estado `cerrada` y 0 apariciones de «Solicitud cerrada.» en la respuesta del segundo POST. CS-08 afirma 302, `Location` al detalle, estado `cerrada` y ninguna consulta capturada con `UPDATE` y `solicitudes_solicitud`. |

## Hallazgos

No se observó una contradicción con la spec. Las 16 pruebas terminaron en OK y ninguna afirmación fallida demuestra un resultado distinto del esperado.

Quedan cláusulas del resultado comprobable sin una afirmación ejecutada:

- CS-02: el `next` del cierre, en GET y en POST con CSRF.
- CS-04: el estado después de abrir un detalle ajeno, y el POST de cierre de un id inexistente.
- CS-06: el 302 al detalle en el primer POST que pasa de `abierta` a `cerrada`.
- CS-07: el POST sin CSRF de un usuario con sesión que no es el dueño. El orden de la spec dice que ese caso también responde 403 y no cambia el estado.

Comprobaciones propuestas, sin agregarlas en esta validación: afirmar `Location` en CP-03 y en el POST con token de CP-04; refrescar el estado en CP-23; un POST con sesión a `cerrar` con un id ausente; en el primer POST del dueño, afirmar 302 y `Location` hacia `/solicitudes/<pk>/`; un POST sin token, con CSRF exigido, desde la sesión de otro usuario.

## Pendientes

- El `next` de `/solicitudes/<pk>/cerrar/` para el anónimo, por GET y por POST con CSRF.
- El estado de la solicitud después de que otro usuario abre su detalle.
- El POST de cierre de un id inexistente.
- El código 302 y su destino en el primer cierre autorizado.
- El POST de cierre sin CSRF hecho por un tercero con sesión.
- El orden de la spec dice que el primer POST autorizado guarda la solicitud una vez. Ninguna prueba ejecutada cuenta los `UPDATE` de ese primer guardado. `test_cs08_repetir_no_actualiza` cuenta el segundo POST.

Fuera de alcance de la spec, y no ejecutado aquí: reabrir, correo, permisos de administración, cambios de modelo y despliegue.

## Conclusión

De CS-01 a CS-08, con las 16 pruebas de la spec ejecutadas el 2026-12-03 sobre la base de pruebas en memoria: 4 verificados (CS-01, CS-03, CS-05, CS-08), 4 parciales (CS-02, CS-04, CS-06, CS-07) y ninguno incumplido. Lo parcial tiene evidencia que pasó y, a la vez, una cláusula del criterio o del orden sin comprobación ejecutada. Esas cláusulas quedan pendientes. Esta validación no modifica la aplicación, las pruebas ni la especificación, y no autoriza un despliegue.
