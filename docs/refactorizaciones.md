# Refactorizaciones

Registro del 2026-12-03. De los tres cambios de estructura recomendados para hacer, se aplicaron dos. No se agregaron funciones, no se corrigió `cerrar` y no se anotó ninguna clave.

| ID | Cambio | Estado |
|---|---|---|
| R1 | Llevar los 51 casos del plan a `manage.py test` | Aplicada |
| R2 | Armar Anterior y Siguiente en la vista | No aplicada |
| R3 | Resolver `getpass` dentro de `handle` | Aplicada |

## R1. El plan entra en la suite

Antes, `respaldo/ejecutar_plan.py` recorría los 51 casos en un solo método y anotaba Cumple o No cumple sin hacer fallar la prueba. `manage.py test` solo veía las cuatro pruebas de `PruebasIniciales`.

Esas cuatro pruebas se conservaron con las mismas afirmaciones. Los casos del plan quedaron en `solicitudes/tests.py`, un método por caso:

| Clase | Casos | Dónde corren |
|---|---|---|
| `PruebasDelContrato` | CP-01 a CP-42 y CP-45 a CP-48 | Base temporal, con 12 solicitudes de ana |
| `PruebasDeSiembra` | CP-49, CP-50 y CP-51 | Base temporal vacía |
| `PruebasDeClave` | CP-43 y CP-44 | Archivos del proyecto y un `check` sin clave |

Cada método afirma el contrato. Django revierte la base al terminar, así que un caso no depende de las filas que haya creado otro. La siembra de CP-49 a CP-51 usa esa base temporal y no `db.sqlite3`.

CP-04 afirma las dos ramas medidas: con token, 302 y la solicitud sigue abierta; sin token, 403 y sigue abierta. CP-44 comprueba `.env`, `.env.example`, `.gitignore` y que `settings.py` lee la clave del entorno. `test_cp44_indice_git` se omite: esta carpeta no tiene directorio `.git`, y esa ausencia no se toma como cumplimiento.

El script de `respaldo/` quedó como registro de la ejecución anterior. El camino para repetir el plan es `manage.py test`.

## R2. Los enlaces de página siguen en la plantilla

Esta refactorización no se aplicó. `listado` sigue entregando los filtros como `parametros.urlencode()`, y `templates/solicitudes/listado.html` sigue armando Anterior y Siguiente con `?{{ filtros }}` y `page`. El comportamiento de CA-11 no cambió.

## R3. La siembra pide la clave al ejecutarse

En `solicitudes/management/commands/sembrar_demo.py`, el import de `getpass` pasó de la carga del módulo al inicio de `handle`. El comando sigue pidiendo la clave en la terminal, crea ana y bruno con 12 solicitudes cada uno, no cambia una clave ya guardada y escribe los mismos dos mensajes.

`PruebasDeSiembra` parchea solo `getpass.getpass` y restaura ese nombre al terminar. Antes tenía que parchear también el nombre que el módulo había fijado al importarse.

## Verificación

```text
.\.venv\Scripts\python.exe manage.py test -v 1
```

Resultado observado el 2026-12-03, después de R1 y de R3: 56 pruebas en 1,362 s. 52 correctas, 3 fallos y 1 omitida. Una corrida posterior, la vigente en `docs/entrega.md`, dejó el mismo veredicto en 1,428 s. `manage.py check` no reportó problemas.

Los tres fallos son los de `cerrar`, afirmados como pide el contrato:

| Prueba | Resultado |
|---|---|
| `test_cp28_get_del_dueno` | El GET del dueño deja la solicitud en `cerrada` |
| `test_cp30_put_del_dueno` | El PUT del dueño deja la solicitud en `cerrada` |
| `test_cp36_segundo_cierre` | El segundo cierre vuelve a mostrar «Solicitud cerrada.» |

CP-49, CP-50 y CP-51 quedaron en OK. Esta pasada no autoriza un despliegue.
El cierre descrito aquí se corrigió después, según `docs/specs/cierre-seguro.md`.
La corrida vigente está en `docs/entrega.md`: 58 pruebas, 57 correctas y 1 omitida.
