# Plan de pruebas de regresión

Contrato: `docs/requerimiento.md`. Los casos se identifican como en
`docs/plan-pruebas.md`. La evidencia sigue en `docs/matriz.md` y
`docs/entrega.md`.

## 1. Qué es regresión en este laboratorio

Una prueba de regresión vuelve a ejecutar una afirmación que ya pasó, después
de un cambio, y exige el mismo resultado. Su objetivo es detectar que una
corrección o una función nueva rompió algo que ya estaba bien.

El plan de contrato comprueba por primera vez CA-01 a CA-12. Un caso pendiente
de ese plan, la primera vez que se ejecuta, no es regresión: es verificación
inicial. Pasa a la regresión recién cuando tiene un resultado real de éxito en
esta versión.

## 2. Línea base ya ejecutada

Ante cualquier cambio de código, plantilla, formulario, configuración o comando
de siembra se vuelve a correr la suite completa.

```text
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test -v 1
```

`manage.py check` no reportó problemas el 2026-12-03. Después del cierre
seguro, la suite dejó 58 pruebas en 1,417 s: 57 correctas y 1 omitida.
Entran en la regresión las que pasaron, incluidos CP-28, CP-30 y CP-36.
`test_cp44_indice_git` se omite y no cuenta como éxito.

Las cuatro pruebas de `PruebasIniciales` siguen intactas y no se relajan para
ocultar un fallo:

| Pieza | Qué debe seguir pasando |
|---|---|
| `test_listado_exige_login` | El GET anónimo del listado responde 302. |
| `test_listado_solo_propias` | Ana ve «Propia» y no ve «Ajena». |
| `test_fecha_normalizada` | `desde=2026-12-01` es válido y queda en esa fecha. |
| `test_rango_invertido` | El formulario rechaza desde posterior a hasta. |

Un fallo nuevo de una prueba que ya estaba en OK es una regresión.

## 3. Cómo entra un caso a la regresión

1. Se ejecuta el caso del plan de contrato.
2. Si el resultado real coincide con el resultado esperado, el caso entra a la
   línea de regresión y se anota la fecha en la matriz.
3. Si no coincide, sigue siendo un fallo de contrato. No se incorpora como
   comportamiento que haya que conservar.
4. Después de cada cambio posterior, el caso incorporado se vuelve a ejecutar.

CA-06 y CA-07 ya se ejecutaron y cumplen: lo ajeno responde 404, y el GET o el
PUT del dueño no cambian el estado. CA-09 también cumple: el segundo cierre no
agrega otro aviso. Esos resultados entran en la regresión.

## 4. Cuándo correrla

| Cambio | Línea base | Casos que ya hayan pasado y, además, estos |
|---|---|---|
| Cualquier cambio | `check` y `manage.py test -v 1` | — |
| Autorización de `detalle` o de `cerrar` | Sí | CP-02, CP-03, CP-04, CP-23 a CP-30, CP-33 a CP-36 |
| Filtros o formulario | Sí | CP-11 a CP-22 |
| Paginación o plantilla del listado | Sí | CP-07, CP-08, CP-09, CP-39 a CP-42. Las cadenas «Propia» y «Ajena» deben seguir encontrándose. |
| Login, logout o CSRF | Sí | CP-01, CP-05, CP-31 a CP-34, CP-45 a CP-48 |
| Descripción o plantilla de detalle | Sí | CP-26, CP-37, CP-38 |
| `settings.py` o archivos de clave | Sí | CP-43 y CP-44 |
| `sembrar_demo` | Sí | CP-49, CP-50 y CP-51 |
| Alta de `q` | Sí | CQ-01 a CQ-05, más CP-06, CP-10, CP-11, CP-18 y CP-39 |

`manage.py test` ya ejecuta los casos que pasaron. La columna de la derecha
indica qué zona mirar si esa área cambió. CQ-01 a CQ-05 siguen fuera, porque
`q` no existe. `test_cp44_indice_git` se omite mientras no haya directorio
`.git`; esa omisión no es un éxito de regresión.

## 5. Registro

Cada repetición anota en `docs/entrega.md` el comando, el cambio que la
motivó y el resultado. En `docs/matriz.md` se actualiza el resultado real.

Una regresión queda abierta cuando una afirmación antes en OK pasa a fallar.
Se corrige el producto o se explica el cambio de contrato. No se ajusta la
prueba para recuperar el OK.

El estado de `02_referencia` y de `03_integrador_resuelto` no se usa como
línea base. Esas carpetas no están en esta copia y sus pruebas no se han
ejecutado aquí.

## 6. Fuera de la regresión

No se vuelve a exigir HTTPS, HSTS ni cookies seguras sobre `runserver` HTTP.
Un aviso de `check --deploy` sobre esos puntos no es una regresión. El ciclo
local tampoco autoriza un despliegue.
