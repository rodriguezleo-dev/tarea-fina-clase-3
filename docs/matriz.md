# Matriz de pruebas

Contrato de `docs/requerimiento.md`. Plan en `docs/plan-pruebas.md`.
Situación al 2026-12-03, después de aplicar `docs/specs/cierre-seguro.md`.
50 casos cumplen y 1 queda parcial (CP-44).
`manage.py check` no reportó problemas. La suite corrió 58 pruebas en 1,417 s: 57 correctas y 1 omitida (`test_cp44_indice_git`).

Las pasadas anteriores del mismo día están en `docs/entrega.md`. En la primera, CP-23 respondía 200. Después de corregir el detalle, responde 404.

Pendiente «No» significa que el caso se ejecutó. El veredicto está en el resultado real.

| Criterio | Prueba | Resultado real | Pendiente |
|---|---|---|---|
| CA-01 | CP-01. Anónimo, GET del listado. | Cumple. 302 a `/accounts/login/?next=/`. | No |
| CA-01 | CP-02. Anónimo, GET del detalle. | Cumple. 302 a `/accounts/login/?next=/solicitudes/1/`. | No |
| CA-01 | CP-03. Anónimo, GET del cierre. | Cumple. 302 a login y el estado sigue `abierta`. | No |
| CA-01 | CP-04. Anónimo, POST del cierre, con y sin CSRF. | Cumple. Con token: 302 y `abierta`. Sin token: 403 y `abierta`. El 403 es el rechazo CSRF de CA-08. | No |
| CA-01 | CP-05. Sesión activa abre el listado. | Cumple. 200. | No |
| CA-02 | CP-06. Ana ve Propia y no ve Ajena. | Cumple. | No |
| CA-02 | CP-07. Primera página con 10. | Cumple. 10 títulos. | No |
| CA-02 | CP-08. Segunda página con 2. | Cumple. 2 títulos. | No |
| CA-02 | CP-09. Orden por fecha e id. | Cumple. Coincide con el orden del modelo. | No |
| CA-02 | CP-10. Bruno no ve títulos de Ana. | Cumple. | No |
| CA-03 | CP-11. Listado sin filtros. | Cumple. 200, sin aviso de corrección, con solicitudes. | No |
| CA-03 | CP-12. Estado vacío no filtra. | Cumple. Aparecen la abierta y la cerrada. | No |
| CA-03 | CP-13. Fecha `03-12-2026`. | Cumple. Formulario inválido: «Introduzca una fecha válida.» | No |
| CA-03 | CP-14. Estado `otro`. | Cumple. Formulario inválido: la opción no está disponible. | No |
| CA-03 | CP-15. `desde=2026-12-01`. | Cumple. Fecha normalizada a 2026-12-01. | No |
| CA-04 | CP-16. Un solo día. | Cumple. Entra el día D; quedan fuera el anterior y el posterior. | No |
| CA-04 | CP-17. Rango con extremos. | Cumple. Entran D1, el intermedio y D2. | No |
| CA-04 | CP-18. Estado y rango juntos. | Cumple. Solo las abiertas dentro del rango. | No |
| CA-05 | CP-19. Formulario con rango invertido. | Cumple. Inválido, con «Desde no puede ser posterior a hasta.» | No |
| CA-05 | CP-20. Listado con rango invertido. | Cumple. Error, texto de corrección y ningún título. | No |
| CA-05 | CP-21. Fecha mal formada en el listado. | Cumple. Corrección y ningún título. | No |
| CA-05 | CP-22. Un campo inválido anula el resto. | Cumple. Corrección y ningún título. | No |
| CA-06 | CP-23. Bruno ve el detalle de Ana. | Cumple, después de la corrección del 2026-12-03. Antes respondía 200 y mostraba el título. Ahora responde 404 y no muestra el título. | No |
| CA-06 | CP-24. Bruno hace POST de cierre sobre lo de Ana. | Cumple. 404 y sigue `abierta`. | No |
| CA-06 | CP-25. Bruno hace GET de cierre sobre lo de Ana. | Cumple. 404 y sigue `abierta`. | No |
| CA-06 | CP-26. Ana abre su detalle. | Cumple. 200, con título y descripción. | No |
| CA-06 | CP-27. Id inexistente. | Cumple. 404 en detalle y en cierre. | No |
| CA-07 | CP-28. GET del dueño. | Cumple. El estado sigue `abierta`. | No |
| CA-07 | CP-29. POST del dueño con CSRF. | Cumple. 302 y estado `cerrada`. | No |
| CA-07 | CP-30. PUT del dueño. | Cumple. El estado sigue `abierta`. | No |
| CA-08 | CP-31. Login sin CSRF. | Cumple. 403 y el listado sigue en 302. | No |
| CA-08 | CP-32. Logout sin CSRF. | Cumple. 403 y el listado sigue en 200. | No |
| CA-08 | CP-33. Cierre sin CSRF. | Cumple. 403 y sigue `abierta`. | No |
| CA-08 | CP-34. Cierre con token válido. | Cumple. 302 y estado `cerrada`. | No |
| CA-09 | CP-35. Primer cierre. | Cumple. Estado `cerrada` y el mensaje aparece una vez. | No |
| CA-09 | CP-36. Segundo cierre. | Cumple. Sigue `cerrada` y el mensaje no vuelve a aparecer. | No |
| CA-10 | CP-37. Descripción con script. | Cumple. El HTML trae `&lt;script&gt;` y no la etiqueta `<script>`. | No |
| CA-10 | CP-38. Descripción con marcas b. | Cumple. El HTML trae el texto escapado y no la etiqueta `<b>`. | No |
| CA-11 | CP-39. Siguiente conserva filtros. | Cumple. `?estado=abierta&desde=2024-04-01&hasta=2024-04-01&page=2`. | No |
| CA-11 | CP-40. `page` una sola vez. | Cumple. Una aparición. | No |
| CA-11 | CP-41. Reemplazo de `page`. | Cumple. El enlace Anterior queda en `page=1` con los mismos filtros. | No |
| CA-11 | CP-42. Limpiar. | Cumple. El enlace apunta a `/`. | No |
| CA-12 | CP-43. Check sin clave. | Cumple. `ImproperlyConfigured` pide configurar `DJANGO_SECRET_KEY`. El valor no se registró. | No |
| CA-12 | CP-44. Clave y base fuera del repositorio. | Parcial. `.env` ausente, `.env.example` presente, settings lee solo el entorno, `db.sqlite3` está ignorada por `*.sqlite3`. No hay directorio `.git`, así que el índice no se comprobó. | Parcial |
| Transversal | CP-45. Login válido. | Cumple. 302 a `/` y el listado responde 200. | No |
| Transversal | CP-46. Login inválido. | Cumple. El formulario responde 200 y el listado sigue en 302. | No |
| Transversal | CP-47. Logout por POST. | Cumple. 302 a `/accounts/login/` y el listado vuelve a 302. | No |
| Transversal | CP-48. Logout por GET. | Cumple. 405 y el listado sigue en 200. | No |
| Transversal | CP-49. Siembra de 12 y 12. | Cumple. ana=12, bruno=12. | No |
| Transversal | CP-50. La siembra conserva claves. | Cumple. Las claves almacenadas no cambiaron. Los valores no se registraron. | No |
| Transversal | CP-51. Clave corta. | Cumple. `CommandError` antes de modificar usuarios. En la base temporal los conteos no cambian. | No |

CQ-01 a CQ-05 no se ejecutaron. La búsqueda por título no está en esta versión.
