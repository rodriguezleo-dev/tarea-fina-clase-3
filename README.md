# EntregaLab — laboratorio final de Cursor

Python 3.10 o posterior. Django 5.2.20, SQLite. Aplicación local de solicitudes.
No necesita Node, Docker, API de IA ni base de datos externa.

## Esta copia

El árbol de trabajo es esta carpeta. No están `02_referencia` ni
`03_integrador_resuelto`. No se copia su estado de aprobación.

El detalle solo muestra solicitudes del usuario en sesión. El cierre solo
acepta POST del dueño. Otro método responde 405 y no cambia el estado. Repetir
el cierre no vuelve a guardar ni a mostrar el aviso. Los casos del contrato
están en `manage.py test`. La búsqueda por título (`q`) no está implementada.
No se ejecuta en un servidor público ni con datos reales.

## Pruebas
Sustituir python por el ejecutable del entorno si no está activado:

```bash
python manage.py check
python manage.py test -v 1
```

La última corrida del 2026-12-03 dejó 58 pruebas: 57 correctas y 1 omitida.
Se omite la prueba del índice git. El detalle está en `docs/entrega.md` y
`docs/matriz.md`.

Para Linux/macOS usar .venv/bin/python y export para variables de entorno,
como se muestra en la guía docente.

## Instalación en PowerShell
Ejecutar dentro de la carpeta elegida:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:DJANGO_SECRET_KEY = (& .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(64))")
$env:DJANGO_DEBUG = "1"
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py sembrar_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Crear una clave local cuando sembrar_demo lo solicite. Usuarios: ana y bruno,
12 solicitudes por usuario. No cambia claves existentes. No se incluyen claves
ni bases de datos. .env.example NO se carga automáticamente. Cada nueva terminal
requiere configurar las variables. Ctrl+C detiene el servidor.

Abrir http://127.0.0.1:8000/accounts/login/.

## Límites
El perfil sirve para HTTP local. check --deploy puede advertir sobre HTTPS,
cookies seguras y HSTS. No activar redirección HTTPS sobre runserver HTTP.
Revisar infraestructura, gestión de secretos, dependencias y configuración antes
de producción. Las pruebas no constituyen una auditoría completa.

## Ejercicio
Agregar q al formulario (opcional, máximo 80 caracteres, strip=True), filtrar
por título con icontains y conservar autorización, filtros y paginación.

## Evidencias
En docs/matriz.md y docs/entrega.md registrar comandos y resultados observados.
No copiar el estado de aprobación de otra versión sin ejecutar sus pruebas.
