# SPEC-01: Cierre seguro de solicitudes

Los identificadores de esta especificación son CS-01 a CS-08. No sustituyen
a CA-01 a CA-12 de `docs/requerimiento.md`.

## Objetivo

Un usuario autenticado puede cerrar una solicitud propia. No puede cambiar
una solicitud de otro usuario.

## Alcance

Detalle y cierre de solicitudes.

## Orden de cada petición

1. Un POST sin CSRF válido responde 403 y no cambia el estado. Vale para el
   anónimo, el dueño y un tercero.
2. Sin sesión, la respuesta es 302 a `/accounts/login/?next=` seguido de la
   ruta pedida. Vale para el detalle y para el cierre.
3. Con sesión, si la solicitud no es de ese usuario o el id no existe, la
   respuesta es 404 y el estado no cambia. Esto se decide antes que el método:
   el GET de una ajena es 404.
4. Si el dueño usa un método distinto de POST, la respuesta es 405 y el estado
   no cambia. Incluye GET, PUT, PATCH, DELETE y HEAD.
5. El POST del dueño, con CSRF y partiendo de `abierta`, deja el registro en
   `cerrada`, lo guarda una vez y responde 302 al detalle de esa solicitud.
6. Repetir ese POST la deja en `cerrada`, no ejecuta otro `UPDATE` sobre la
   solicitud y no agrega otro aviso «Solicitud cerrada.». La respuesta es 302
   al mismo detalle.

## Criterios

| ID | Escenario | Resultado comprobable |
|---|---|---|
| CS-01 | Anónimo abre el detalle | 302 al login, con `next` de esa ruta |
| CS-02 | Anónimo pide el cierre, por GET o por POST con CSRF | 302 al login, con `next` del cierre, y el estado sigue igual |
| CS-03 | El dueño abre su detalle | 200 y la página muestra el título de esa solicitud |
| CS-04 | Alguien con sesión abre o cierra una ajena, o un id inexistente | 404 y el estado sigue igual |
| CS-05 | El dueño cierra con GET, PUT, PATCH, DELETE o HEAD | 405 y el estado sigue `abierta` |
| CS-06 | El dueño cierra con POST y CSRF, partiendo de abierta | El registro queda `cerrada` y la respuesta es 302 al detalle |
| CS-07 | POST de cierre sin CSRF | 403 y el estado sigue igual |
| CS-08 | El dueño repite el POST con CSRF | Sigue `cerrada`, no hay otro `UPDATE` de la solicitud y el aviso aparece 0 veces |

## Fuera de alcance

- Reabrir solicitudes
- Notificaciones por correo
- Permisos especiales para administradores
- Cambios de modelos
- Despliegue en producción

## Evidencias

Responsable: `solicitudes/views.py`, funciones `detalle` y `cerrar`.

| Criterio | Prueba |
|---|---|
| CS-01 | `test_cp02_detalle_anonimo` |
| CS-02 | `test_cp03_cierre_get_anonimo`, `test_cp04_cierre_post_anonimo` |
| CS-03 | `test_cp26_detalle_propio` |
| CS-04 | `test_cp23_detalle_ajeno`, `test_cp24_post_ajeno`, `test_cp25_get_ajeno`, `test_cp27_id_inexistente` |
| CS-05 | `test_cs05_metodos_distintos_de_post`, `test_cp28_get_del_dueno`, `test_cp30_put_del_dueno` |
| CS-06 | `test_cp29_post_del_dueno`, `test_cp35_primer_cierre` |
| CS-07 | `test_cp33_cierre_sin_csrf` |
| CS-08 | `test_cp36_segundo_cierre`, `test_cs08_repetir_no_actualiza` |

El comando y el resultado de la corrida quedan en `docs/entrega.md`.
