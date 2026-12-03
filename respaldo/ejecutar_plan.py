"""Ejecuta los casos CP del plan. No forma parte de la suite."""
import json
import os
import re
import subprocess
import sys
import unittest
from datetime import date, timedelta
from html import unescape
from pathlib import Path

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client, TestCase
from django.test.runner import DiscoverRunner
from django.urls import reverse
from django.utils import timezone

import getpass
import solicitudes.management.commands.sembrar_demo as sembrar
from solicitudes.forms import FiltroSolicitudForm
from solicitudes.models import Solicitud

BASE = Path(__file__).resolve().parent.parent
RESULTADOS = []
CLAVE = "PlanLocal-2026x"


def anotar(caso, criterio, esperado, real, estado):
    RESULTADOS.append({
        "caso": caso, "criterio": criterio, "esperado": esperado,
        "real": real, "estado": estado,
    })


def usar_clave(valor):
    getpass.getpass = lambda *args, **kwargs: valor
    sembrar.getpass = lambda *args, **kwargs: valor


def sembrar_y_clave():
    User = get_user_model()
    usuarios_antes = User.objects.count()
    solicitudes_antes = Solicitud.objects.count()
    ana = User.objects.filter(username="ana").first()
    bruno = User.objects.filter(username="bruno").first()
    hash_ana = ana.password if ana else None
    hash_bruno = bruno.password if bruno else None

    usar_clave("1234567")
    try:
        call_command("sembrar_demo", traceback=True)
        real_debil, debil_ok = "El comando terminó sin error.", False
    except CommandError:
        real_debil, debil_ok = "CommandError antes de modificar usuarios.", True
    usuarios_despues = User.objects.count()
    solicitudes_despues = Solicitud.objects.count()
    intactos = usuarios_despues == usuarios_antes and solicitudes_despues == solicitudes_antes
    anotar(
        "CP-51", "Transversal",
        "Clave corta: error y sin usuarios nuevos a medias.",
        f"{real_debil} Usuarios {usuarios_antes}->{usuarios_despues}, solicitudes {solicitudes_antes}->{solicitudes_despues}.",
        "Cumple" if debil_ok and intactos else "No cumple",
    )

    usar_clave("OtraClave-Distinta-2026")
    call_command("sembrar_demo", traceback=True)
    ana_ahora = User.objects.filter(username="ana").first()
    bruno_ahora = User.objects.filter(username="bruno").first()
    mismas = (
        ana_ahora and bruno_ahora
        and ana_ahora.password == hash_ana
        and bruno_ahora.password == hash_bruno
    )
    anotar(
        "CP-50", "Transversal",
        "Una segunda siembra conserva las claves ya guardadas.",
        "Las claves almacenadas se conservan." if mismas else "Alguna clave almacenada cambió.",
        "Cumple" if mismas else "No cumple",
    )
    n_ana = Solicitud.objects.filter(propietario__username="ana").count()
    n_bruno = Solicitud.objects.filter(propietario__username="bruno").count()
    anotar(
        "CP-49", "Transversal",
        "ana y bruno existen, con 12 solicitudes cada uno.",
        f"ana={n_ana}, bruno={n_bruno}.",
        "Cumple" if n_ana == 12 and n_bruno == 12 else "No cumple",
    )


def archivos_clave():
    env = os.environ.copy()
    env.pop("DJANGO_SECRET_KEY", None)
    proc = subprocess.run(
        [sys.executable, str(BASE / "manage.py"), "check"],
        cwd=BASE, env=env, capture_output=True, text=True,
    )
    salida = proc.stderr + proc.stdout
    pide_clave = "ImproperlyConfigured" in salida and "DJANGO_SECRET_KEY" in salida
    anotar(
        "CP-43", "CA-12",
        "Sin clave, manage.py check se detiene y pide configurarla.",
        "ImproperlyConfigured pide DJANGO_SECRET_KEY en la terminal." if pide_clave else f"Código {proc.returncode} sin el mensaje esperado.",
        "Cumple" if pide_clave else "No cumple",
    )
    env_ausente = not (BASE / ".env").exists()
    ejemplo = (BASE / ".env.example").exists()
    base_local = (BASE / "db.sqlite3").exists()
    ignore = (BASE / ".gitignore").read_text(encoding="utf-8")
    ignora = ".env" in ignore and "*.sqlite3" in ignore and "!.env.example" in ignore
    es_git = (BASE / ".git").exists()
    settings_src = (BASE / "config" / "settings.py").read_text(encoding="utf-8")
    solo_entorno = 'os.environ.get("DJANGO_SECRET_KEY"' in settings_src and "dotenv" not in settings_src
    ok_archivos = env_ausente and ejemplo and solo_entorno and base_local and ignora
    partes = [
        ".env ausente" if env_ausente else ".env presente",
        ".env.example presente" if ejemplo else ".env.example ausente",
        "settings lee solo el entorno" if solo_entorno else "settings no confirma la carga exclusiva del entorno",
        "db.sqlite3 existe y *.sqlite3 está en .gitignore" if base_local and ignora else "la base o el ignore no coinciden",
        "hay repositorio git" if es_git else "no hay directorio .git",
    ]
    anotar(
        "CP-44", "CA-12",
        "Sin .env de clave, .env.example no se carga y la base no entra al repositorio.",
        "; ".join(partes) + ".",
        "Cumple" if ok_archivos and es_git else ("Parcial" if ok_archivos else "No cumple"),
    )


def conserva_filtros(href):
    return all(parte in href for parte in ("estado=abierta", "desde=2024-04-01", "hasta=2024-04-01"))


class Plan(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.ana = User.objects.create_user(username="ana", password=CLAVE)
        cls.bruno = User.objects.create_user(username="bruno", password=CLAVE)
        hoy = timezone.localdate()
        cls.propia = Solicitud.objects.create(
            titulo="Propia", propietario=cls.ana, fecha=hoy,
            descripcion="Descripcion propia", estado=Solicitud.Estado.ABIERTA,
        )
        cls.cerrada = Solicitud.objects.create(
            titulo="Cerrada-ana", propietario=cls.ana, fecha=hoy - timedelta(days=1),
            estado=Solicitud.Estado.CERRADA,
        )
        for n in range(3, 13):
            Solicitud.objects.create(
                titulo=f"Item-{n:02d}", propietario=cls.ana,
                fecha=hoy - timedelta(days=n - 1), estado=Solicitud.Estado.ABIERTA,
            )
        cls.ajena = Solicitud.objects.create(
            titulo="Ajena", propietario=cls.bruno, fecha=hoy,
            descripcion="Descripcion ajena", estado=Solicitud.Estado.ABIERTA,
        )

    def titulos(self, respuesta):
        return re.findall(r"/solicitudes/\d+/\">([^<]+)", respuesta.content.decode())

    def todas(self, client, params=None):
        params = dict(params or {})
        vistos, paginas = [], []
        for page in range(1, 15):
            consulta = dict(params)
            if page > 1 or "page" in consulta:
                consulta["page"] = page
            respuesta = client.get(reverse("listado"), consulta)
            paginas.append(respuesta)
            vistos.extend(self.titulos(respuesta))
            if "Siguiente" not in respuesta.content.decode():
                break
        return vistos, paginas

    def test_plan(self):
        self.ca01()
        self.ca02()
        self.ca03_y_05()
        self.ca04()
        self.ca06_a_11()
        self.transversales()

    def ca01(self):
        anon = Client()
        r = anon.get(reverse("listado"))
        anotar("CP-01", "CA-01", "302 a /accounts/login/?next=/.",
               f"{r.status_code} {r.get('Location', '')}",
               "Cumple" if r.status_code == 302 and r["Location"] == "/accounts/login/?next=/" else "No cumple")
        r = anon.get(reverse("detalle", args=[self.propia.pk]))
        esperado = f"/accounts/login/?next=/solicitudes/{self.propia.pk}/"
        anotar("CP-02", "CA-01", "302 a login con next del detalle.",
               f"{r.status_code} {r.get('Location', '')}",
               "Cumple" if r.status_code == 302 and r["Location"] == esperado else "No cumple")
        objetivo = Solicitud.objects.create(
            titulo="Cierre-anon-get", propietario=self.ana, estado=Solicitud.Estado.ABIERTA,
        )
        r = anon.get(reverse("cerrar", args=[objetivo.pk]))
        objetivo.refresh_from_db()
        anotar("CP-03", "CA-01", "302 a login y el estado sigue abierta.",
               f"{r.status_code} {r.get('Location', '')}; estado={objetivo.estado}",
               "Cumple" if r.status_code == 302 and objetivo.estado == "abierta" else "No cumple")
        otro = Solicitud.objects.create(
            titulo="Cierre-anon-post", propietario=self.ana, estado=Solicitud.Estado.ABIERTA,
        )
        csrf = Client(enforce_csrf_checks=True)
        csrf.get(reverse("login"))
        token = csrf.cookies["csrftoken"].value
        con = csrf.post(reverse("cerrar", args=[otro.pk]), {"csrfmiddlewaretoken": token})
        otro.refresh_from_db()
        estado_con = otro.estado
        sin = csrf.post(reverse("cerrar", args=[otro.pk]), {})
        otro.refresh_from_db()
        con_ok = con.status_code == 302 and estado_con == "abierta"
        if con_ok and sin.status_code == 302 and otro.estado == "abierta":
            estado = "Cumple"
        elif con_ok and sin.status_code == 403 and otro.estado == "abierta":
            estado = "Parcial"
        else:
            estado = "No cumple"
        anotar("CP-04", "CA-01", "POST anónimo, con o sin CSRF: 302 y estado abierta.",
               f"Con token: {con.status_code}, estado={estado_con}. Sin token: {sin.status_code}, estado={otro.estado}.",
               estado)
        ana = Client()
        ana.force_login(self.ana)
        r = ana.get(reverse("listado"))
        anotar("CP-05", "CA-01", "Con sesión, el listado responde 200.",
               f"{r.status_code}",
               "Cumple" if r.status_code == 200 and "Mis solicitudes" in r.content.decode() else "No cumple")

    def ca02(self):
        Solicitud.objects.filter(titulo__startswith="Cierre-anon").delete()
        ana = Client()
        ana.force_login(self.ana)
        primera = ana.get(reverse("listado"))
        cuerpo = primera.content.decode()
        anotar("CP-06", "CA-02", "Contiene Propia y no contiene Ajena.",
               f"Propia={'Propia' in cuerpo}; Ajena={'Ajena' in cuerpo}",
               "Cumple" if "Propia" in cuerpo and "Ajena" not in cuerpo else "No cumple")
        anotar("CP-07", "CA-02", "La primera página muestra 10.",
               f"{len(self.titulos(primera))} títulos.",
               "Cumple" if len(self.titulos(primera)) == 10 else "No cumple")
        segunda = ana.get(reverse("listado"), {"page": 2})
        anotar("CP-08", "CA-02", "La segunda página muestra las 2 restantes.",
               f"{len(self.titulos(segunda))} títulos.",
               "Cumple" if len(self.titulos(segunda)) == 2 else "No cumple")
        vistos, _ = self.todas(ana)
        orden = list(Solicitud.objects.filter(propietario=self.ana).order_by("-fecha", "-pk").values_list("titulo", flat=True))
        anotar("CP-09", "CA-02", "Orden fecha descendente e id descendente.",
               "Coincide con el orden del modelo." if vistos == orden else f"Página {vistos}; modelo {orden}.",
               "Cumple" if vistos == orden else "No cumple")
        bruno = Client()
        bruno.force_login(self.bruno)
        de_bruno, _ = self.todas(bruno)
        de_ana = set(Solicitud.objects.filter(propietario=self.ana).values_list("titulo", flat=True))
        filtrados = sorted(de_ana.intersection(de_bruno))
        anotar("CP-10", "CA-02", "Bruno no ve títulos de Ana.",
               "Ningún título de Ana." if not filtrados else f"Vistos: {filtrados}.",
               "Cumple" if not filtrados else "No cumple")

    def ca03_y_05(self):
        ana = Client()
        ana.force_login(self.ana)
        r = ana.get(reverse("listado"))
        texto = r.content.decode()
        anotar("CP-11", "CA-03", "Sin filtros, el formulario es válido y hay solicitudes.",
               f"{r.status_code}; corrección={'Corrige los filtros' in texto}; títulos={len(self.titulos(r))}",
               "Cumple" if r.status_code == 200 and "Corrige los filtros" not in texto and self.titulos(r) else "No cumple")
        vistos, _ = self.todas(ana, {"estado": ""})
        anotar("CP-12", "CA-03", "Estado vacío no filtra: se ven abierta y cerrada.",
               f"Propia={'Propia' in vistos}; Cerrada-ana={'Cerrada-ana' in vistos}",
               "Cumple" if "Propia" in vistos and "Cerrada-ana" in vistos else "No cumple")
        f13 = FiltroSolicitudForm({"desde": "03-12-2026"})
        anotar("CP-13", "CA-03", "desde=03-12-2026 es inválido en el formulario.",
               "Inválido: introduzca una fecha válida." if not f13.is_valid() and "desde" in f13.errors else f"válido={f13.is_valid()}",
               "Cumple" if not f13.is_valid() and "desde" in f13.errors else "No cumple")
        f14 = FiltroSolicitudForm({"estado": "otro"})
        anotar("CP-14", "CA-03", "estado=otro es inválido en el formulario.",
               "Inválido: opción no disponible." if not f14.is_valid() and "estado" in f14.errors else f"válido={f14.is_valid()}",
               "Cumple" if not f14.is_valid() and "estado" in f14.errors else "No cumple")
        f15 = FiltroSolicitudForm({"desde": "2026-12-01"})
        anotar("CP-15", "CA-03", "desde=2026-12-01 queda en esa fecha.",
               f"válido={f15.is_valid()}; valor={f15.cleaned_data.get('desde') if f15.is_valid() else None}",
               "Cumple" if f15.is_valid() and f15.cleaned_data["desde"] == date(2026, 12, 1) else "No cumple")
        f19 = FiltroSolicitudForm({"desde": "2026-12-02", "hasta": "2026-12-01"})
        mensaje = "Desde no puede ser posterior a hasta."
        anotar("CP-19", "CA-05", "Rango invertido inválido, con ese mensaje.",
               "Inválido, con el mensaje previsto." if not f19.is_valid() and mensaje in f19.non_field_errors() else "No apareció el mensaje.",
               "Cumple" if not f19.is_valid() and mensaje in f19.non_field_errors() else "No cumple")

        def vista(params, nombres):
            respuesta = ana.get(reverse("listado"), params)
            cuerpo = respuesta.content.decode()
            return cuerpo, [n for n in nombres if n in cuerpo]

        cuerpo, presentes = vista({"desde": "2026-12-02", "hasta": "2026-12-01"}, ["Propia", "Ajena", "Item-03"])
        anotar("CP-20", "CA-05", "Rango invertido: error, texto de corrección y ninguna solicitud.",
               f"mensaje={mensaje in cuerpo}; corrección={'Corrige los filtros' in cuerpo}; títulos={presentes or 'ninguno'}",
               "Cumple" if mensaje in cuerpo and "Corrige los filtros" in cuerpo and not presentes else "No cumple")
        cuerpo, presentes = vista({"desde": "03-12-2026"}, ["Propia", "Item-03"])
        anotar("CP-21", "CA-05", "Fecha mal formada: error y ninguna solicitud.",
               f"corrección={'Corrige los filtros' in cuerpo}; títulos={presentes or 'ninguno'}",
               "Cumple" if "Corrige los filtros" in cuerpo and not presentes else "No cumple")
        cuerpo, presentes = vista({"estado": "abierta", "desde": "03-12-2026"}, ["Propia", "Item-03"])
        anotar("CP-22", "CA-05", "Un campo inválido vacía el resultado.",
               f"corrección={'Corrige los filtros' in cuerpo}; títulos={presentes or 'ninguno'}",
               "Cumple" if "Corrige los filtros" in cuerpo and not presentes else "No cumple")

    def ca04(self):
        ana = Client()
        ana.force_login(self.ana)
        d = date(2024, 1, 15)
        Solicitud.objects.create(titulo="T16-D", propietario=self.ana, fecha=d, estado="abierta")
        Solicitud.objects.create(titulo="T16-ANTES", propietario=self.ana, fecha=d - timedelta(days=1), estado="abierta")
        Solicitud.objects.create(titulo="T16-DESPUES", propietario=self.ana, fecha=d + timedelta(days=1), estado="abierta")
        vistos, _ = self.todas(ana, {"desde": "2024-01-15", "hasta": "2024-01-15"})
        anotar("CP-16", "CA-04", "El día D entra; el anterior y el posterior quedan fuera.",
               f"{vistos}", "Cumple" if vistos == ["T16-D"] else "No cumple")
        for titulo, fecha in (
            ("T17-D1", date(2024, 2, 1)), ("T17-MEDIO", date(2024, 2, 2)), ("T17-D2", date(2024, 2, 3)),
            ("T17-FUERA", date(2024, 2, 4)), ("T17-ANTES", date(2024, 1, 31)),
        ):
            Solicitud.objects.create(titulo=titulo, propietario=self.ana, fecha=fecha, estado="abierta")
        vistos, _ = self.todas(ana, {"desde": "2024-02-01", "hasta": "2024-02-03"})
        anotar("CP-17", "CA-04", "Entran D1, el día intermedio y D2.",
               f"{vistos}", "Cumple" if vistos == ["T17-D2", "T17-MEDIO", "T17-D1"] else "No cumple")
        for titulo, fecha, estado in (
            ("T18-A", date(2024, 3, 1), "abierta"), ("T18-C", date(2024, 3, 2), "cerrada"),
            ("T18-B", date(2024, 3, 3), "abierta"), ("T18-D", date(2024, 3, 5), "abierta"),
            ("T18-FUERA", date(2024, 3, 6), "abierta"),
        ):
            Solicitud.objects.create(titulo=titulo, propietario=self.ana, fecha=fecha, estado=estado)
        vistos, _ = self.todas(ana, {"estado": "abierta", "desde": "2024-03-01", "hasta": "2024-03-05"})
        anotar("CP-18", "CA-04", "Solo abiertas dentro del rango.",
               f"{vistos}", "Cumple" if vistos == ["T18-D", "T18-B", "T18-A"] else "No cumple")

    def ca06_a_11(self):
        ana = Client()
        ana.force_login(self.ana)
        bruno = Client()
        bruno.force_login(self.bruno)
        r = bruno.get(reverse("detalle", args=[self.propia.pk]))
        anotar("CP-23", "CA-06", "Bruno recibe 404 al ver lo de Ana.",
               f"{r.status_code}", "Cumple" if r.status_code == 404 else "No cumple")
        de_ana = Solicitud.objects.create(titulo="De-ana-post", propietario=self.ana, estado="abierta")
        r = bruno.post(reverse("cerrar", args=[de_ana.pk]))
        de_ana.refresh_from_db()
        anotar("CP-24", "CA-06", "POST de Bruno sobre lo de Ana: 404 y sigue abierta.",
               f"{r.status_code}; estado={de_ana.estado}",
               "Cumple" if r.status_code == 404 and de_ana.estado == "abierta" else "No cumple")
        de_get = Solicitud.objects.create(titulo="De-ana-get", propietario=self.ana, estado="abierta")
        r = bruno.get(reverse("cerrar", args=[de_get.pk]))
        de_get.refresh_from_db()
        anotar("CP-25", "CA-06", "GET de Bruno sobre lo de Ana: 404 y sigue abierta.",
               f"{r.status_code}; estado={de_get.estado}",
               "Cumple" if r.status_code == 404 and de_get.estado == "abierta" else "No cumple")
        r = ana.get(reverse("detalle", args=[self.propia.pk]))
        cuerpo = r.content.decode()
        anotar("CP-26", "CA-06", "Ana ve su título y su descripción.",
               f"{r.status_code}; titulo={'Propia' in cuerpo}; descripcion={'Descripcion propia' in cuerpo}",
               "Cumple" if r.status_code == 200 and "Propia" in cuerpo and "Descripcion propia" in cuerpo else "No cumple")
        rd = ana.get(reverse("detalle", args=[999999]))
        rc = ana.get(reverse("cerrar", args=[999999]))
        anotar("CP-27", "CA-06", "Id inexistente: 404 en detalle y en cierre.",
               f"detalle={rd.status_code}; cierre={rc.status_code}",
               "Cumple" if rd.status_code == 404 and rc.status_code == 404 else "No cumple")
        por_get = Solicitud.objects.create(titulo="Cierre-get", propietario=self.ana, estado="abierta")
        ana.get(reverse("cerrar", args=[por_get.pk]))
        por_get.refresh_from_db()
        anotar("CP-28", "CA-07", "GET del dueño no cambia el estado.",
               f"estado={por_get.estado}", "Cumple" if por_get.estado == "abierta" else "No cumple")
        por_put = Solicitud.objects.create(titulo="Cierre-put", propietario=self.ana, estado="abierta")
        token_client = Client(enforce_csrf_checks=True)
        token_client.force_login(self.ana)
        token_client.get(reverse("listado"))
        token = token_client.cookies["csrftoken"].value
        token_client.put(reverse("cerrar", args=[por_put.pk]), HTTP_X_CSRFTOKEN=token)
        por_put.refresh_from_db()
        anotar("CP-30", "CA-07", "PUT del dueño no cambia el estado.",
               f"estado={por_put.estado}", "Cumple" if por_put.estado == "abierta" else "No cumple")
        csrf = Client(enforce_csrf_checks=True)
        login = csrf.post(reverse("login"), {"username": "ana", "password": CLAVE})
        sigue = csrf.get(reverse("listado"))
        anotar("CP-31", "CA-08", "Login sin CSRF: 403 y sin sesión.",
               f"login={login.status_code}; listado siguiente={sigue.status_code}",
               "Cumple" if login.status_code == 403 and sigue.status_code == 302 else "No cumple")
        sesion = Client(enforce_csrf_checks=True)
        sesion.force_login(self.ana)
        sesion.get(reverse("listado"))
        salida = sesion.post(reverse("logout"), {})
        despues = sesion.get(reverse("listado"))
        anotar("CP-32", "CA-08", "Logout sin CSRF: 403 y la sesión sigue.",
               f"logout={salida.status_code}; listado={despues.status_code}",
               "Cumple" if salida.status_code == 403 and despues.status_code == 200 else "No cumple")
        por_csrf = Solicitud.objects.create(titulo="Cierre-csrf", propietario=self.ana, estado="abierta")
        bloqueado = sesion.post(reverse("cerrar", args=[por_csrf.pk]), {})
        por_csrf.refresh_from_db()
        anotar("CP-33", "CA-08", "Cierre sin CSRF: 403 y sigue abierta.",
               f"{bloqueado.status_code}; estado={por_csrf.estado}",
               "Cumple" if bloqueado.status_code == 403 and por_csrf.estado == "abierta" else "No cumple")
        por_post = Solicitud.objects.create(titulo="Cierre-post", propietario=self.ana, estado="abierta")
        sesion.get(reverse("detalle", args=[por_post.pk]))
        token = sesion.cookies["csrftoken"].value
        hecho = sesion.post(reverse("cerrar", args=[por_post.pk]), {"csrfmiddlewaretoken": token})
        por_post.refresh_from_db()
        ok_post = por_post.estado == "cerrada" and hecho.status_code in (302, 200)
        anotar("CP-29", "CA-07", "POST con CSRF deja la solicitud cerrada.",
               f"{hecho.status_code}; estado={por_post.estado}", "Cumple" if ok_post else "No cumple")
        anotar("CP-34", "CA-08", "El POST con token válido sigue su curso.",
               f"{hecho.status_code}; estado={por_post.estado}", "Cumple" if ok_post else "No cumple")
        idem = Solicitud.objects.create(titulo="Cierre-idem", propietario=self.ana, estado="abierta", descripcion="Idem")
        sesion.get(reverse("listado"))
        token = sesion.cookies["csrftoken"].value
        primero = sesion.post(reverse("cerrar", args=[idem.pk]), {"csrfmiddlewaretoken": token}, follow=True)
        idem.refresh_from_db()
        veces = primero.content.decode().count("Solicitud cerrada.")
        anotar("CP-35", "CA-09", "El primer cierre persiste y el mensaje aparece una vez.",
               f"estado={idem.estado}; mensajes={veces}",
               "Cumple" if idem.estado == "cerrada" and veces == 1 else "No cumple")
        sesion.get(reverse("listado"))
        token = sesion.cookies["csrftoken"].value
        segundo = sesion.post(reverse("cerrar", args=[idem.pk]), {"csrfmiddlewaretoken": token}, follow=True)
        idem.refresh_from_db()
        veces2 = segundo.content.decode().count("Solicitud cerrada.")
        anotar("CP-36", "CA-09", "El segundo cierre no agrega otro mensaje.",
               f"estado={idem.estado}; mensajes={veces2}",
               "Cumple" if idem.estado == "cerrada" and veces2 == 0 else "No cumple")
        self.propia.descripcion = "<script>alert(1)</script>"
        self.propia.save()
        r = ana.get(reverse("detalle", args=[self.propia.pk]))
        cuerpo = r.content.decode()
        anotar("CP-37", "CA-10", "El script se ve escapado y no como etiqueta.",
               f"escapado={'&lt;script&gt;' in cuerpo}; etiqueta={'<script>' in cuerpo}",
               "Cumple" if "&lt;script&gt;" in cuerpo and "<script>" not in cuerpo else "No cumple")
        self.propia.descripcion = "<b>negrita</b>"
        self.propia.save()
        r = ana.get(reverse("detalle", args=[self.propia.pk]))
        cuerpo = r.content.decode()
        anotar("CP-38", "CA-10", "Las marcas b se muestran como texto.",
               f"escapado={'&lt;b&gt;negrita&lt;/b&gt;' in cuerpo}; etiqueta={'<b>' in cuerpo}",
               "Cumple" if "&lt;b&gt;negrita&lt;/b&gt;" in cuerpo and "<b>" not in cuerpo else "No cumple")
        for n in range(1, 12):
            Solicitud.objects.create(titulo=f"PAG-{n:02d}", propietario=self.ana, fecha=date(2024, 4, 1), estado="abierta")
        consulta = {"estado": "abierta", "desde": "2024-04-01", "hasta": "2024-04-01"}
        pagina = ana.get(reverse("listado"), consulta)
        crudo = pagina.content.decode()
        encontrado = re.search(r'href="([^"]+)">Siguiente', crudo)
        href = unescape(encontrado.group(1)) if encontrado else ""
        anotar("CP-39", "CA-11", "Siguiente conserva estado, desde y hasta.",
               href or "sin enlace Siguiente", "Cumple" if conserva_filtros(href) else "No cumple")
        anotar("CP-40", "CA-11", "page aparece una sola vez.",
               f"{href.count('page=')} en {href}", "Cumple" if href.count("page=") == 1 else "No cumple")
        pagina2 = ana.get(href) if href else None
        anterior = re.search(r'href="([^"]+)">Anterior', pagina2.content.decode()) if pagina2 else None
        href_ant = unescape(anterior.group(1)) if anterior else ""
        anotar("CP-41", "CA-11", "El enlace a la página 1 reemplaza page y conserva los filtros.",
               href_ant or "sin enlace Anterior",
               "Cumple" if href_ant.count("page=") == 1 and "page=1" in href_ant and conserva_filtros(href_ant) else "No cumple")
        limpio = 'href="/">Limpiar' in crudo or 'class="enlace-boton" href="/"' in crudo
        anotar("CP-42", "CA-11", "Limpiar abre el listado sin query.",
               "El enlace Limpiar apunta a /." if limpio else "No se encontró el enlace sin query.",
               "Cumple" if limpio else "No cumple")

    def transversales(self):
        csrf = Client(enforce_csrf_checks=True)
        csrf.get(reverse("login"))
        token = csrf.cookies["csrftoken"].value
        entrada = csrf.post(reverse("login"), {"username": "ana", "password": CLAVE, "csrfmiddlewaretoken": token})
        lista = csrf.get(reverse("listado"))
        anotar("CP-45", "Transversal", "Login válido redirige al listado con sesión.",
               f"login={entrada.status_code} {entrada.get('Location', '')}; listado={lista.status_code}",
               "Cumple" if entrada.status_code == 302 and entrada["Location"] == "/" and lista.status_code == 200 else "No cumple")
        malo = Client(enforce_csrf_checks=True)
        malo.get(reverse("login"))
        token = malo.cookies["csrftoken"].value
        fallo = malo.post(reverse("login"), {"username": "ana", "password": "clave-incorrecta-2026", "csrfmiddlewaretoken": token})
        puerta = malo.get(reverse("listado"))
        anotar("CP-46", "Transversal", "Login inválido no crea sesión.",
               f"login={fallo.status_code}; listado={puerta.status_code}",
               "Cumple" if fallo.status_code == 200 and puerta.status_code == 302 else "No cumple")
        sale = Client(enforce_csrf_checks=True)
        sale.force_login(self.ana)
        sale.get(reverse("listado"))
        token = sale.cookies["csrftoken"].value
        fuera = sale.post(reverse("logout"), {"csrfmiddlewaretoken": token})
        despues = sale.get(reverse("listado"))
        anotar("CP-47", "Transversal", "Logout POST vuelve al login y el listado exige autenticación.",
               f"logout={fuera.status_code} {fuera.get('Location', '')}; listado={despues.status_code}",
               "Cumple" if fuera.status_code == 302 and despues.status_code == 302 else "No cumple")
        queda = Client()
        queda.force_login(self.ana)
        metodo = queda.get(reverse("logout"))
        sigue = queda.get(reverse("listado"))
        anotar("CP-48", "Transversal", "GET de logout responde 405 y la sesión sigue.",
               f"logout={metodo.status_code}; listado={sigue.status_code}",
               "Cumple" if metodo.status_code == 405 and sigue.status_code == 200 else "No cumple")


def main():
    sembrar_y_clave()
    archivos_clave()
    runner = DiscoverRunner(verbosity=0, interactive=False)
    runner.setup_test_environment()
    old = runner.setup_databases()
    try:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(Plan)
        resultado = unittest.TextTestRunner(verbosity=0).run(suite)
        if not resultado.wasSuccessful():
            print("FALLO_INTERNO")
            for fallo in resultado.failures + resultado.errors:
                print(fallo[1][:1500])
    finally:
        runner.teardown_databases(old)
        runner.teardown_test_environment()
    orden = {f"CP-{n:02d}": n for n in range(1, 52)}
    RESULTADOS.sort(key=lambda fila: orden.get(fila["caso"], 99))
    print("RESULTADOS_JSON=" + json.dumps(RESULTADOS, ensure_ascii=False))
    cumple = sum(1 for f in RESULTADOS if f["estado"] == "Cumple")
    print(f"TOTAL={len(RESULTADOS)} CUMPLE={cumple} OTROS={len(RESULTADOS) - cumple}")


if __name__ == "__main__":
    main()
