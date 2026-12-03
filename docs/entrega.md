# Entrega de evidencias

Registro del 2026-12-03. La matriz vigente está en `docs/matriz.md`.
No se anota ningún valor de `DJANGO_SECRET_KEY` ni de claves de usuario.
Estas comprobaciones no autorizan un despliegue.

## Situación actual

`detalle` solo muestra solicitudes del usuario en sesión. `cerrar` solo acepta
POST del dueño: otro método responde 405 y no cambia el estado. Un POST
autorizado deja la solicitud en `cerrada`. Repetirlo no vuelve a guardarla ni
agrega otro aviso. La especificación está en `docs/specs/cierre-seguro.md`.
Los 51 casos del plan están en `manage.py test`, junto con
`test_cs05_metodos_distintos_de_post` y `test_cs08_repetir_no_actualiza`.
La siembra de la suite usa una base temporal. `getpass` se importa dentro de
`handle`. Los enlaces Anterior y Siguiente siguen armándose en la plantilla.

```text
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test -v 1
```

`manage.py check` no reportó problemas. La suite dejó 58 pruebas en 1,417 s:
57 correctas y 1 omitida (`test_cp44_indice_git`). En casos del plan: 50
cumplen y CP-44 queda parcial. CP-28, CP-30 y CP-36 cumplen.

## Pasada inicial

Los casos se ejecutaron con un script aparte. La suite oficial todavía tenía
solo cuatro pruebas. La siembra y la clave se miraron sobre el entorno local.

```text
.\.venv\Scripts\python.exe manage.py test -v 1
```

Resultado observado de esa suite: 4 pruebas, OK, 0,052 s.

51 casos del script: 45 cumplen, 2 quedan parciales y 4 no cumplen.

No cumplían, con el resultado del contrato como esperado:

- CP-23. Bruno abre el detalle de Ana y recibe 200. El contrato pide 404.
- CP-28. El GET de cierre del dueño deja la solicitud en `cerrada`.
- CP-30. El PUT de cierre del dueño deja la solicitud en `cerrada`.
- CP-36. El segundo cierre mantiene `cerrada` y vuelve a mostrar «Solicitud cerrada.».

Parciales de esa pasada:

- CP-04. El POST anónimo con token CSRF responde 302 y no cambia el estado. Sin token responde 403 y tampoco cambia el estado. El texto del caso pedía 302 en las dos ramas. Después, la suite pasó a afirmar el 403 como cumplimiento de CA-08.
- CP-44. Los archivos de clave y el ignore se comprobaron. Esta carpeta no tiene directorio `.git`, así que el índice del repositorio no se revisó.

En esa pasada, CP-51 dejó los conteos de la base local en 2 usuarios y 24
solicitudes. La prueba actual usa la base temporal y solo afirma que los
conteos de esa base no cambian.

La búsqueda por título no se ejecutó: el formulario de esta versión no tiene `q`.

## Segunda ejecución, después de corregir el detalle

Se volvió a ejecutar el plan de 51 casos. `manage.py check` no reportó
problemas y `manage.py test -v 1` dejó las 4 pruebas originales en OK, en 0,057 s.

Resultado: 46 cumplen, 2 parciales y 3 no cumplen. El único caso que cambió
frente a la pasada inicial es CP-23, que pasó a 404. CP-28, CP-30 y CP-36
siguen sin cumplir.

El identificador PT-16 no está en el repositorio. Se aplicó a la prueba del
detalle de otro propietario (CA-06, CP-23). El respaldo previo está en
`respaldo/views_antes_pt16.py`.

Antes: Bruno recibía 200 y veía el título de Ana. Después: Bruno recibe 404 y
no ve el título. Ana sigue viendo el suyo.

## Refactorizaciones

El detalle está en `docs/refactorizaciones.md`. Se aplicaron el pase del plan
a `manage.py test` y la lectura de `getpass` dentro de `handle`. No se armaron
en la vista los enlaces Anterior y Siguiente. La corrida de esa etapa dejó 56
pruebas en 1,362 s, con los mismos 3 fallos y la misma omisión. Después, el
cierre seguro dejó la corrida vigente de la sección «Situación actual»: 58
pruebas en 1,417 s, 57 correctas y 1 omitida.

