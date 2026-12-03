# Plan de pruebas de EntregaLab

Versión de inicio. Contrato: `docs/requerimiento.md` (CA-01 a CA-12).
Este documento define el proceso y los casos de contrato. No es el plan de
regresión: ese está en `docs/plan-regresion.md`. El registro de evidencia está
en `docs/matriz.md` y los comandos observados, en `docs/entrega.md`.

## 1. Proceso

1. Leer el contrato y no cambiar sus criterios.
2. Preparar el entorno local con datos ficticios. La clave de Django solo vive
   en la terminal. No se anota en estos documentos.
3. Ejecutar `manage.py check` y `manage.py test -v 1` con el Python de `.venv`.
   Los casos de este plan ya están en esa suite.
4. Conservar las cuatro pruebas iniciales y no relajar ninguna afirmación para
   ocultar un fallo.
5. Anotar en la matriz el resultado real de lo ejecutado. Lo no ejecutado queda
   pendiente. Una lectura del código es hipótesis, no resultado.
6. Anotar en la entrega el comando y lo observado.
7. Cerrar el ciclo solo con esta versión. El estado de `02_referencia` o de
   `03_integrador_resuelto` no se copia.
8. El cierre de estas pruebas no autoriza un despliegue.

## 2. Alcance

Entra listado, detalle, cierre, login, logout y `sembrar_demo`.

Cada criterio tiene al menos un caso. Si el criterio junta varias condiciones,
hay un caso por condición. El resultado esperado es el del contrato. Si el
código se aparta, el caso sigue esperando el contrato.

Queda fuera de esta versión la búsqueda por título (`q`). Queda fuera el
despliegue, HTTPS, HSTS, datos reales y una auditoría completa. También queda
fuera alta, edición, borrado y registro de usuarios, porque esta versión no los
ofrece.

## 3. Entorno y datos

| Dato | Regla de la prueba |
|---|---|
| Dirección | `127.0.0.1`. El README usa el puerto 8000. Si ese puerto está ocupado, otro puerto de loopback, sin salir de la máquina. |
| Clave de Django | Variable `DJANGO_SECRET_KEY` en la terminal. `DJANGO_DEBUG=1` solo para el servidor local. |
| Suite automática | Base temporal, destruida al terminar. `PruebasIniciales` usa `ana` y `bruno` con «Propia» y «Ajena». `PruebasDelContrato` usa 12 solicitudes de ana. CP-49 a CP-51 siembran en otra base temporal, vacía al empezar. |
| Datos de demostración | `sembrar_demo` en la base local: `ana` y `bruno`, 12 solicitudes cada uno. La clave local cumple el mínimo y no es una clave común. No se copia en este plan. La suite no usa esa base. |
| CSRF en la suite | El cliente de prueba de Django no aplica CSRF salvo que el caso lo active con `enforce_csrf_checks`. |

## 4. Reglas de evidencia

- Un caso está probado cuando se ejecutó en esta versión.
- El resultado real describe lo observado, incluido un fallo.
- Pendiente significa que esa afirmación todavía no se ejecutó.
- De una clave o secreto se registra el archivo y el tipo de exposición. No el valor.
- `check --deploy` puede advertir HTTPS, cookies seguras y HSTS. Eso describe el perfil HTTP local y no es un fallo de este laboratorio.

## 5. Pruebas que ya existen

| Prueba | Criterio que toca | Lo que afirma | Lo que deja fuera |
|---|---|---|---|
| `test_listado_exige_login` | CA-01 | El GET anónimo del listado responde 302. | `next`, detalle y cierre. |
| `test_listado_solo_propias` | CA-02 | Ana ve «Propia» y no ve «Ajena». | El tamaño de página y el orden. |
| `test_fecha_normalizada` | CA-03 | `desde=2026-12-01` es válido y queda como fecha. | Campos omitidos y valores inválidos. |
| `test_rango_invertido` | CA-05 | El formulario rechaza desde posterior a hasta. | El listado vacío y el mensaje en la página. |

Esas cuatro pruebas siguen en `PruebasIniciales` y no se relajaron. Cada caso CP tiene además un método en la misma suite. La última corrida está en la sección 10 y en `docs/entrega.md`.

## 6. Casos del contrato

### CA-01. Autenticación

| ID | Actor | Precondición | Acción | Resultado esperado |
|---|---|---|---|---|
| CP-01 | Anónimo | Existe una solicitud. | GET `/` | 302 a `/accounts/login/?next=/`. |
| CP-02 | Anónimo | Existe una solicitud. | GET `/solicitudes/<pk>/` | 302 a login con `next` de esa ruta. |
| CP-03 | Anónimo | Solicitud abierta. | GET `/solicitudes/<pk>/cerrar/` | 302 a login. El estado sigue `abierta`. |
| CP-04 | Anónimo | Solicitud abierta. | POST de cierre, con token y sin token. | Con token: 302 y el estado sigue `abierta`. Sin token: 403 y el estado sigue `abierta`. |
| CP-05 | Ana | Sesión iniciada. | GET `/` | 200 y el listado. |

### CA-02. Listado propio y paginación

| ID | Actor | Precondición | Acción | Resultado esperado |
|---|---|---|---|---|
| CP-06 | Ana | Datos de la suite. | GET `/` | La página contiene «Propia» y no contiene «Ajena». |
| CP-07 | Ana | 12 solicitudes propias. | GET `/` | La primera página muestra 10. |
| CP-08 | Ana | 12 solicitudes propias. | GET `/?page=2` | La segunda página muestra las 2 restantes. |
| CP-09 | Ana | Fechas repetidas y distintas. | GET `/` | Orden por fecha descendente y, en empate, por id descendente. |
| CP-10 | Bruno | Datos de la suite o de la demo. | GET `/` | No aparece ningún título de Ana. |

### CA-03. Filtros opcionales, validados en el formulario

| ID | Actor | Precondición | Acción | Resultado esperado |
|---|---|---|---|---|
| CP-11 | Ana | Tiene solicitudes. | GET `/` sin estado, desde ni hasta. | El formulario es válido y lista sus solicitudes. |
| CP-12 | Ana | Solicitudes abiertas y cerradas. | GET con `estado` vacío. | No filtra por estado. |
| CP-13 | Ana | Ninguna especial. | Formulario con `desde=03-12-2026`. | Inválido. El formulario es el único punto de validación. |
| CP-14 | Ana | Ninguna especial. | Formulario con `estado=otro`. | Inválido. |
| CP-15 | Ana | Ninguna especial. | Formulario con `desde=2026-12-01`. | Válido y la fecha queda en 1 de diciembre de 2026. |

### CA-04. Rango inclusivo y combinación

| ID | Actor | Precondición | Acción | Resultado esperado |
|---|---|---|---|---|
| CP-16 | Ana | Solicitudes el día D, el anterior y el posterior. | `desde=D` y `hasta=D`. | Entra la del día D. Quedan fuera la anterior y la posterior. |
| CP-17 | Ana | Solicitudes en D1, entre D1 y D2, y fuera. | `desde=D1` y `hasta=D2`, con D1 anterior a D2. | Entran D1, el día intermedio y D2. |
| CP-18 | Ana | Abiertas y cerradas dentro y fuera del rango. | `estado=abierta` más el rango. | Solo abiertas cuyo día está dentro del rango. |

### CA-05. Filtro inválido

| ID | Actor | Precondición | Acción | Resultado esperado |
|---|---|---|---|---|
| CP-19 | Ana | Ninguna especial. | Formulario con desde posterior a hasta. | Inválido. Mensaje «Desde no puede ser posterior a hasta.» |
| CP-20 | Ana | Tiene solicitudes visibles sin filtro. | GET del listado con ese rango invertido. | Se ve el error y el texto de corrección. No aparece ninguna solicitud. |
| CP-21 | Ana | Tiene solicitudes. | GET con `desde=03-12-2026`. | Error de formulario y ninguna solicitud. |
| CP-22 | Ana | Tiene solicitudes. | GET con `estado=abierta` y `desde` mal formado. | El campo inválido vacía el resultado aunque el otro valor sea aceptable. |

### CA-06. Solicitud de otro propietario

| ID | Actor | Precondición | Acción | Resultado esperado |
|---|---|---|---|---|
| CP-23 | Bruno | Existe la solicitud de Ana. | GET del detalle. | 404. |
| CP-24 | Bruno | Solicitud de Ana abierta. | POST de cierre. | 404. El estado sigue `abierta`. |
| CP-25 | Bruno | Solicitud de Ana abierta. | GET de cierre. | 404. El estado sigue `abierta`. |
| CP-26 | Ana | Es dueña. | GET de su detalle. | 200, con su título y su descripción. |
| CP-27 | Ana | Id que no existe. | GET del detalle y del cierre. | 404 en las dos rutas. |

`detalle` y `cerrar` consultan `solicitudes_autorizadas`. CP-23, CP-24 y CP-25 se
ejecutaron: la solicitud ajena responde 404 y no cambia de estado.

### CA-07. El cierre solo por POST

| ID | Actor | Precondición | Acción | Resultado esperado |
|---|---|---|---|---|
| CP-28 | Ana | Solicitud propia abierta. | GET de cierre. | El estado sigue `abierta`. |
| CP-29 | Ana | Solicitud propia abierta. | POST de cierre con CSRF válido. | El estado queda `cerrada`. |
| CP-30 | Ana | Solicitud propia abierta. | PUT de cierre. | El estado sigue `abierta`. |

`cerrar` responde 405 si el dueño no usa POST y no cambia el estado. Un POST
autorizado deja la solicitud en `cerrada`. Repetirlo no vuelve a guardarla ni
agrega otro aviso. CP-28, CP-29, CP-30 y CP-36 cumplen. El detalle está en
`docs/specs/cierre-seguro.md`.

### CA-08. CSRF

| ID | Actor | Precondición | Acción | Resultado esperado |
|---|---|---|---|---|
| CP-31 | Ana | Cliente con CSRF activo. | POST `/accounts/login/` sin token. | 403. No hay sesión. |
| CP-32 | Ana | Sesión iniciada y CSRF activo. | POST `/accounts/logout/` sin token. | 403. La sesión sigue. |
| CP-33 | Ana | Solicitud propia abierta y CSRF activo. | POST de cierre sin token. | 403. El estado sigue `abierta`. |
| CP-34 | Ana | Solicitud propia abierta. | POST de cierre con token válido. | El cierre sigue su curso. |

### CA-09. Cierre persistente e idempotente

| ID | Actor | Precondición | Acción | Resultado esperado |
|---|---|---|---|---|
| CP-35 | Ana | Solicitud propia abierta. | Un POST de cierre autorizado. | El estado queda `cerrada` y aparece una vez «Solicitud cerrada.» |
| CP-36 | Ana | Esa solicitud ya está cerrada. | Un segundo POST de cierre. | Sigue `cerrada`. No aparece otro mensaje ni otra transición. |

### CA-10. Descripción escapada

| ID | Actor | Precondición | Acción | Resultado esperado |
|---|---|---|---|---|
| CP-37 | Ana | Descripción `<script>alert(1)</script>`. | GET del detalle. | El HTML contiene el texto escapado y no contiene la etiqueta `<script>` sin escapar. |
| CP-38 | Ana | Descripción `<b>negrita</b>`. | GET del detalle. | El navegador muestra las marcas como texto. |

### CA-11. Paginación y filtros

| ID | Actor | Precondición | Acción | Resultado esperado |
|---|---|---|---|---|
| CP-39 | Ana | Más de 10 solicitudes y filtros `estado`, `desde` y `hasta` válidos. | Mirar el enlace Siguiente. | El enlace conserva los tres filtros. |
| CP-40 | Ana | La misma consulta. | Leer la query del enlace. | `page` aparece una sola vez. |
| CP-41 | Ana | Está en la página 2 con filtros. | Seguir el enlace a la página 1. | `page` queda en 1 y los filtros se mantienen. No se repite `page`. |
| CP-42 | Ana | El listado tiene filtros aplicados. | Seguir «Limpiar». | La dirección es el listado, sin query. |

### CA-12. Clave fuera del repositorio

| ID | Actor | Precondición | Acción | Resultado esperado |
|---|---|---|---|---|
| CP-43 | Operador | Terminal sin `DJANGO_SECRET_KEY`. | `manage.py check`. | Se detiene con `ImproperlyConfigured` y pide configurar la clave en la terminal. |
| CP-44 | Operador | Árbol de esta copia. | Revisar archivos de clave y de base, sin abrir su contenido secreto. | No hay `.env` con clave. `.env.example` no se carga solo. La base local no forma parte del repositorio. |

## 7. Casos transversales

| ID | Actor | Precondición | Acción | Resultado esperado |
|---|---|---|---|---|
| CP-45 | Ana | Clave correcta. | POST de login con CSRF. | Redirige al listado y la sesión queda iniciada. |
| CP-46 | Anónimo | Clave incorrecta. | POST de login con CSRF. | Vuelve al formulario. No hay sesión. |
| CP-47 | Ana | Sesión iniciada. | POST de logout con CSRF. | Redirige al login. El listado vuelve a exigir autenticación. |
| CP-48 | Ana | Sesión iniciada. | GET `/accounts/logout/`. | 405. La sesión sigue. |
| CP-49 | Operador | Base migrada. | `sembrar_demo` con clave válida. | Existen `ana` y `bruno`, con 12 solicitudes cada uno. |
| CP-50 | Operador | Esos usuarios ya tienen clave. | Ejecutar `sembrar_demo` otra vez. | Las claves anteriores se conservan. |
| CP-51 | Operador | Base migrada. | `sembrar_demo` con clave demasiado corta o común. | El comando termina con error y no deja usuarios nuevos a medias. |

## 8. Incremento posterior: búsqueda por título

Estos casos no califican el contrato actual. Se activan cuando exista `q`.

| ID | Condición que debe cumplir |
|---|---|
| CQ-01 | `q` es opcional. Vacío, no agrega filtro. |
| CQ-02 | Máximo 80 caracteres. 81 caracteres dejan el formulario inválido y el listado sin resultados. |
| CQ-03 | `strip=True`: los espacios de los extremos no forman parte de la búsqueda. |
| CQ-04 | Filtra el título con `icontains`. |
| CQ-05 | Sigue exigiendo sesión, sigue ocultando lo de otro dueño y conserva estado, fechas y paginación. |

## 9. Fuera de este plan

No se exige redirección HTTPS sobre `runserver`. No se exige alta, edición ni
borrado de solicitudes. No se exige registro de usuarios. Un aviso de
`check --deploy` sobre HTTPS, cookies seguras o HSTS no aprueba ni reprueba
estos casos.

## 10. Estado de la ejecución

El 2026-12-03 se ejecutaron los 51 casos. El detalle está en `docs/matriz.md`
y los comandos, en `docs/entrega.md`.

En la primera pasada cumplían 45, quedaban parciales CP-04 y CP-44, y no
cumplían CP-23, CP-28, CP-30 y CP-36. Después de corregir el detalle, CP-23
pasó a 404.

Hoy los casos viven en `manage.py test`. `manage.py check` no reportó
problemas. Después de aplicar `docs/specs/cierre-seguro.md`, la suite dejó 58
pruebas en 1,417 s: 57 correctas y 1 omitida (`test_cp44_indice_git`). En la
matriz son 50 casos que cumplen y CP-44 parcial. CP-28, CP-30 y CP-36 cumplen.
