import os
import re
import subprocess
import sys
from io import StringIO
from datetime import date, timedelta
from html import unescape
from pathlib import Path

import getpass
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import Client, SimpleTestCase, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from .forms import FiltroSolicitudForm
from .models import Solicitud

BASE = Path(__file__).resolve().parent.parent
CLAVE = "PlanLocal-2026x"
MENSAJE_CIERRE = "Solicitud cerrada."
MENSAJE_RANGO = "Desde no puede ser posterior a hasta."

class PruebasIniciales(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = get_user_model().objects.create_user(username="ana")
        cls.bruno = get_user_model().objects.create_user(username="bruno")
        cls.propia = Solicitud.objects.create(titulo="Propia", propietario=cls.ana)
        cls.ajena = Solicitud.objects.create(titulo="Ajena", propietario=cls.bruno)

    def test_listado_exige_login(self):
        self.assertEqual(self.client.get(reverse("listado")).status_code, 302)

    def test_listado_solo_propias(self):
        self.client.force_login(self.ana)
        respuesta = self.client.get(reverse("listado"))
        self.assertContains(respuesta, "Propia")
        self.assertNotContains(respuesta, "Ajena")

    def test_rango_invertido(self):
        form = FiltroSolicitudForm({"desde": "2026-12-02", "hasta": "2026-12-01"})
        self.assertFalse(form.is_valid())

    def test_fecha_normalizada(self):
        form = FiltroSolicitudForm({"desde": "2026-12-01"})
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["desde"], date(2026, 12, 1))


def titulos(respuesta):
    return re.findall(r"/solicitudes/\d+/\">([^<]+)", respuesta.content.decode())


def recorrer(client, params=None):
    params = dict(params or {})
    vistos = []
    for page in range(1, 15):
        consulta = dict(params)
        if page > 1 or "page" in consulta:
            consulta["page"] = page
        respuesta = client.get(reverse("listado"), consulta)
        vistos.extend(titulos(respuesta))
        if "Siguiente" not in respuesta.content.decode():
            break
    return vistos


def conserva_filtros(href):
    return all(parte in href for parte in ("estado=abierta", "desde=2024-04-01", "hasta=2024-04-01"))


def enlace(contenido, texto):
    hallado = re.search(rf'href="([^"]+)">{texto}', contenido)
    return unescape(hallado.group(1)) if hallado else ""


class PruebasDelContrato(TestCase):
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
        Solicitud.objects.create(
            titulo="Cerrada-ana", propietario=cls.ana, fecha=hoy - timedelta(days=1),
            estado=Solicitud.Estado.CERRADA,
        )
        for numero in range(3, 13):
            Solicitud.objects.create(
                titulo=f"Item-{numero:02d}", propietario=cls.ana,
                fecha=hoy - timedelta(days=numero - 1), estado=Solicitud.Estado.ABIERTA,
            )
        cls.ajena = Solicitud.objects.create(
            titulo="Ajena", propietario=cls.bruno, fecha=hoy,
            descripcion="Descripcion ajena", estado=Solicitud.Estado.ABIERTA,
        )

    def test_cp01_listado_anonimo(self):
        respuesta = Client().get(reverse("listado"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta["Location"], "/accounts/login/?next=/")

    def test_cp02_detalle_anonimo(self):
        respuesta = Client().get(reverse("detalle", args=[self.propia.pk]))
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta["Location"], f"/accounts/login/?next=/solicitudes/{self.propia.pk}/")

    def test_cp03_cierre_get_anonimo(self):
        solicitud = Solicitud.objects.create(
            titulo="Cierre-anon-get", propietario=self.ana, estado=Solicitud.Estado.ABIERTA,
        )
        respuesta = Client().get(reverse("cerrar", args=[solicitud.pk]))
        solicitud.refresh_from_db()
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(solicitud.estado, "abierta")

    def test_cp04_cierre_post_anonimo(self):
        solicitud = Solicitud.objects.create(
            titulo="Cierre-anon-post", propietario=self.ana, estado=Solicitud.Estado.ABIERTA,
        )
        csrf = Client(enforce_csrf_checks=True)
        csrf.get(reverse("login"))
        token = csrf.cookies["csrftoken"].value
        con = csrf.post(reverse("cerrar", args=[solicitud.pk]), {"csrfmiddlewaretoken": token})
        solicitud.refresh_from_db()
        self.assertEqual(con.status_code, 302)
        self.assertEqual(solicitud.estado, "abierta")
        sin = csrf.post(reverse("cerrar", args=[solicitud.pk]), {})
        solicitud.refresh_from_db()
        self.assertEqual(sin.status_code, 403)
        self.assertEqual(solicitud.estado, "abierta")

    def test_cp05_listado_con_sesion(self):
        ana = Client()
        ana.force_login(self.ana)
        respuesta = ana.get(reverse("listado"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Mis solicitudes")

    def test_cp06_solo_propias(self):
        ana = Client()
        ana.force_login(self.ana)
        respuesta = ana.get(reverse("listado"))
        self.assertContains(respuesta, "Propia")
        self.assertNotContains(respuesta, "Ajena")

    def test_cp07_primera_pagina(self):
        ana = Client()
        ana.force_login(self.ana)
        self.assertEqual(len(titulos(ana.get(reverse("listado")))), 10)

    def test_cp08_segunda_pagina(self):
        ana = Client()
        ana.force_login(self.ana)
        self.assertEqual(len(titulos(ana.get(reverse("listado"), {"page": 2}))), 2)

    def test_cp09_orden(self):
        ana = Client()
        ana.force_login(self.ana)
        orden = list(
            Solicitud.objects.filter(propietario=self.ana)
            .order_by("-fecha", "-pk")
            .values_list("titulo", flat=True)
        )
        self.assertEqual(recorrer(ana), orden)

    def test_cp10_bruno_no_ve_ana(self):
        bruno = Client()
        bruno.force_login(self.bruno)
        de_ana = set(Solicitud.objects.filter(propietario=self.ana).values_list("titulo", flat=True))
        self.assertFalse(de_ana.intersection(recorrer(bruno)))

    def test_cp11_sin_filtros(self):
        ana = Client()
        ana.force_login(self.ana)
        respuesta = ana.get(reverse("listado"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotContains(respuesta, "Corrige los filtros")
        self.assertTrue(titulos(respuesta))

    def test_cp12_estado_vacio(self):
        ana = Client()
        ana.force_login(self.ana)
        vistos = recorrer(ana, {"estado": ""})
        self.assertIn("Propia", vistos)
        self.assertIn("Cerrada-ana", vistos)

    def test_cp13_fecha_invalida(self):
        form = FiltroSolicitudForm({"desde": "03-12-2026"})
        self.assertFalse(form.is_valid())
        self.assertIn("desde", form.errors)

    def test_cp14_estado_invalido(self):
        form = FiltroSolicitudForm({"estado": "otro"})
        self.assertFalse(form.is_valid())
        self.assertIn("estado", form.errors)

    def test_cp15_fecha_normalizada(self):
        form = FiltroSolicitudForm({"desde": "2026-12-01"})
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["desde"], date(2026, 12, 1))

    def test_cp16_dia_inclusivo(self):
        dia = date(2024, 1, 15)
        Solicitud.objects.create(titulo="T16-D", propietario=self.ana, fecha=dia, estado="abierta")
        Solicitud.objects.create(titulo="T16-ANTES", propietario=self.ana, fecha=dia - timedelta(days=1), estado="abierta")
        Solicitud.objects.create(titulo="T16-DESPUES", propietario=self.ana, fecha=dia + timedelta(days=1), estado="abierta")
        ana = Client()
        ana.force_login(self.ana)
        self.assertEqual(recorrer(ana, {"desde": "2024-01-15", "hasta": "2024-01-15"}), ["T16-D"])

    def test_cp17_rango_inclusivo(self):
        for titulo, fecha in (
            ("T17-D1", date(2024, 2, 1)),
            ("T17-MEDIO", date(2024, 2, 2)),
            ("T17-D2", date(2024, 2, 3)),
            ("T17-FUERA", date(2024, 2, 4)),
            ("T17-ANTES", date(2024, 1, 31)),
        ):
            Solicitud.objects.create(titulo=titulo, propietario=self.ana, fecha=fecha, estado="abierta")
        ana = Client()
        ana.force_login(self.ana)
        self.assertEqual(
            recorrer(ana, {"desde": "2024-02-01", "hasta": "2024-02-03"}),
            ["T17-D2", "T17-MEDIO", "T17-D1"],
        )

    def test_cp18_filtros_combinados(self):
        for titulo, fecha, estado in (
            ("T18-A", date(2024, 3, 1), "abierta"),
            ("T18-C", date(2024, 3, 2), "cerrada"),
            ("T18-B", date(2024, 3, 3), "abierta"),
            ("T18-D", date(2024, 3, 5), "abierta"),
            ("T18-FUERA", date(2024, 3, 6), "abierta"),
        ):
            Solicitud.objects.create(titulo=titulo, propietario=self.ana, fecha=fecha, estado=estado)
        ana = Client()
        ana.force_login(self.ana)
        self.assertEqual(
            recorrer(ana, {"estado": "abierta", "desde": "2024-03-01", "hasta": "2024-03-05"}),
            ["T18-D", "T18-B", "T18-A"],
        )

    def test_cp19_rango_invertido_en_formulario(self):
        form = FiltroSolicitudForm({"desde": "2026-12-02", "hasta": "2026-12-01"})
        self.assertFalse(form.is_valid())
        self.assertIn(MENSAJE_RANGO, form.non_field_errors())

    def test_cp20_rango_invertido_en_listado(self):
        ana = Client()
        ana.force_login(self.ana)
        respuesta = ana.get(reverse("listado"), {"desde": "2026-12-02", "hasta": "2026-12-01"})
        cuerpo = respuesta.content.decode()
        self.assertIn(MENSAJE_RANGO, cuerpo)
        self.assertIn("Corrige los filtros", cuerpo)
        self.assertFalse(any(nombre in cuerpo for nombre in ("Propia", "Ajena", "Item-03")))

    def test_cp21_fecha_mal_formada_en_listado(self):
        ana = Client()
        ana.force_login(self.ana)
        respuesta = ana.get(reverse("listado"), {"desde": "03-12-2026"})
        cuerpo = respuesta.content.decode()
        self.assertIn("Corrige los filtros", cuerpo)
        self.assertNotIn("Propia", cuerpo)
        self.assertNotIn("Item-03", cuerpo)

    def test_cp22_un_campo_invalido_vacia(self):
        ana = Client()
        ana.force_login(self.ana)
        respuesta = ana.get(reverse("listado"), {"estado": "abierta", "desde": "03-12-2026"})
        cuerpo = respuesta.content.decode()
        self.assertIn("Corrige los filtros", cuerpo)
        self.assertNotIn("Propia", cuerpo)
        self.assertNotIn("Item-03", cuerpo)

    def test_cp23_detalle_ajeno(self):
        bruno = Client()
        bruno.force_login(self.bruno)
        respuesta = bruno.get(reverse("detalle", args=[self.propia.pk]))
        self.assertEqual(respuesta.status_code, 404)

    def test_cp24_post_ajeno(self):
        solicitud = Solicitud.objects.create(titulo="De-ana-post", propietario=self.ana, estado="abierta")
        bruno = Client()
        bruno.force_login(self.bruno)
        respuesta = bruno.post(reverse("cerrar", args=[solicitud.pk]))
        solicitud.refresh_from_db()
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(solicitud.estado, "abierta")

    def test_cp25_get_ajeno(self):
        solicitud = Solicitud.objects.create(titulo="De-ana-get", propietario=self.ana, estado="abierta")
        bruno = Client()
        bruno.force_login(self.bruno)
        respuesta = bruno.get(reverse("cerrar", args=[solicitud.pk]))
        solicitud.refresh_from_db()
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(solicitud.estado, "abierta")

    def test_cp26_detalle_propio(self):
        ana = Client()
        ana.force_login(self.ana)
        respuesta = ana.get(reverse("detalle", args=[self.propia.pk]))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Propia")
        self.assertContains(respuesta, "Descripcion propia")

    def test_cp27_id_inexistente(self):
        ana = Client()
        ana.force_login(self.ana)
        self.assertEqual(ana.get(reverse("detalle", args=[999999])).status_code, 404)
        self.assertEqual(ana.get(reverse("cerrar", args=[999999])).status_code, 404)

    def test_cp28_get_del_dueno(self):
        solicitud = Solicitud.objects.create(titulo="Cierre-get", propietario=self.ana, estado="abierta")
        ana = Client()
        ana.force_login(self.ana)
        ana.get(reverse("cerrar", args=[solicitud.pk]))
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, "abierta")

    def test_cp29_post_del_dueno(self):
        solicitud = Solicitud.objects.create(titulo="Cierre-post", propietario=self.ana, estado="abierta")
        sesion = Client(enforce_csrf_checks=True)
        sesion.force_login(self.ana)
        sesion.get(reverse("detalle", args=[solicitud.pk]))
        token = sesion.cookies["csrftoken"].value
        respuesta = sesion.post(reverse("cerrar", args=[solicitud.pk]), {"csrfmiddlewaretoken": token})
        solicitud.refresh_from_db()
        self.assertIn(respuesta.status_code, (302, 200))
        self.assertEqual(solicitud.estado, "cerrada")

    def test_cp30_put_del_dueno(self):
        solicitud = Solicitud.objects.create(titulo="Cierre-put", propietario=self.ana, estado="abierta")
        sesion = Client(enforce_csrf_checks=True)
        sesion.force_login(self.ana)
        sesion.get(reverse("listado"))
        token = sesion.cookies["csrftoken"].value
        sesion.put(reverse("cerrar", args=[solicitud.pk]), HTTP_X_CSRFTOKEN=token)
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, "abierta")

    def test_cp31_login_sin_csrf(self):
        csrf = Client(enforce_csrf_checks=True)
        login = csrf.post(reverse("login"), {"username": "ana", "password": CLAVE})
        self.assertEqual(login.status_code, 403)
        self.assertEqual(csrf.get(reverse("listado")).status_code, 302)

    def test_cp32_logout_sin_csrf(self):
        sesion = Client(enforce_csrf_checks=True)
        sesion.force_login(self.ana)
        sesion.get(reverse("listado"))
        self.assertEqual(sesion.post(reverse("logout"), {}).status_code, 403)
        self.assertEqual(sesion.get(reverse("listado")).status_code, 200)

    def test_cp33_cierre_sin_csrf(self):
        solicitud = Solicitud.objects.create(titulo="Cierre-csrf", propietario=self.ana, estado="abierta")
        sesion = Client(enforce_csrf_checks=True)
        sesion.force_login(self.ana)
        sesion.get(reverse("listado"))
        respuesta = sesion.post(reverse("cerrar", args=[solicitud.pk]), {})
        solicitud.refresh_from_db()
        self.assertEqual(respuesta.status_code, 403)
        self.assertEqual(solicitud.estado, "abierta")

    def test_cp34_post_con_token(self):
        solicitud = Solicitud.objects.create(titulo="Cierre-token", propietario=self.ana, estado="abierta")
        sesion = Client(enforce_csrf_checks=True)
        sesion.force_login(self.ana)
        sesion.get(reverse("detalle", args=[solicitud.pk]))
        token = sesion.cookies["csrftoken"].value
        respuesta = sesion.post(reverse("cerrar", args=[solicitud.pk]), {"csrfmiddlewaretoken": token})
        solicitud.refresh_from_db()
        self.assertIn(respuesta.status_code, (302, 200))
        self.assertEqual(solicitud.estado, "cerrada")

    def test_cp35_primer_cierre(self):
        solicitud = Solicitud.objects.create(
            titulo="Cierre-idem", propietario=self.ana, estado="abierta", descripcion="Idem",
        )
        sesion = Client(enforce_csrf_checks=True)
        sesion.force_login(self.ana)
        sesion.get(reverse("listado"))
        token = sesion.cookies["csrftoken"].value
        primero = sesion.post(
            reverse("cerrar", args=[solicitud.pk]),
            {"csrfmiddlewaretoken": token},
            follow=True,
        )
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, "cerrada")
        self.assertEqual(primero.content.decode().count(MENSAJE_CIERRE), 1)

    def test_cp36_segundo_cierre(self):
        solicitud = Solicitud.objects.create(
            titulo="Cierre-idem", propietario=self.ana, estado="abierta", descripcion="Idem",
        )
        sesion = Client(enforce_csrf_checks=True)
        sesion.force_login(self.ana)
        sesion.get(reverse("listado"))
        token = sesion.cookies["csrftoken"].value
        sesion.post(reverse("cerrar", args=[solicitud.pk]), {"csrfmiddlewaretoken": token}, follow=True)
        sesion.get(reverse("listado"))
        token = sesion.cookies["csrftoken"].value
        segundo = sesion.post(
            reverse("cerrar", args=[solicitud.pk]),
            {"csrfmiddlewaretoken": token},
            follow=True,
        )
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, "cerrada")
        self.assertEqual(segundo.content.decode().count(MENSAJE_CIERRE), 0)

    def test_cs05_metodos_distintos_de_post(self):
        solicitud = Solicitud.objects.create(titulo="Cierre-metodo", propietario=self.ana, estado="abierta")
        ana = Client()
        ana.force_login(self.ana)
        for metodo in ("get", "put", "patch", "delete", "head"):
            respuesta = getattr(ana, metodo)(reverse("cerrar", args=[solicitud.pk]))
            solicitud.refresh_from_db()
            self.assertEqual(respuesta.status_code, 405, metodo)
            self.assertEqual(solicitud.estado, "abierta", metodo)

    def test_cs08_repetir_no_actualiza(self):
        solicitud = Solicitud.objects.create(titulo="Cierre-sin-update", propietario=self.ana, estado="abierta")
        sesion = Client(enforce_csrf_checks=True)
        sesion.force_login(self.ana)
        sesion.get(reverse("detalle", args=[solicitud.pk]))
        token = sesion.cookies["csrftoken"].value
        sesion.post(reverse("cerrar", args=[solicitud.pk]), {"csrfmiddlewaretoken": token})
        sesion.get(reverse("listado"))
        token = sesion.cookies["csrftoken"].value
        with CaptureQueriesContext(connection) as consultas:
            respuesta = sesion.post(
                reverse("cerrar", args=[solicitud.pk]),
                {"csrfmiddlewaretoken": token},
            )
        actualizaciones = [
            consulta["sql"] for consulta in consultas.captured_queries
            if "UPDATE" in consulta["sql"].upper() and "solicitudes_solicitud" in consulta["sql"]
        ]
        solicitud.refresh_from_db()
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta["Location"], f"/solicitudes/{solicitud.pk}/")
        self.assertEqual(solicitud.estado, "cerrada")
        self.assertEqual(actualizaciones, [])

    def test_cp37_script_escapado(self):
        Solicitud.objects.filter(pk=self.propia.pk).update(descripcion="<script>alert(1)</script>")
        ana = Client()
        ana.force_login(self.ana)
        cuerpo = ana.get(reverse("detalle", args=[self.propia.pk])).content.decode()
        self.assertIn("&lt;script&gt;", cuerpo)
        self.assertNotIn("<script>", cuerpo)

    def test_cp38_marcas_escapadas(self):
        Solicitud.objects.filter(pk=self.propia.pk).update(descripcion="<b>negrita</b>")
        ana = Client()
        ana.force_login(self.ana)
        cuerpo = ana.get(reverse("detalle", args=[self.propia.pk])).content.decode()
        self.assertIn("&lt;b&gt;negrita&lt;/b&gt;", cuerpo)
        self.assertNotIn("<b>", cuerpo)

    def test_cp39_siguiente_conserva_filtros(self):
        self._filas_de_paginacion()
        ana = Client()
        ana.force_login(self.ana)
        pagina = ana.get(reverse("listado"), {"estado": "abierta", "desde": "2024-04-01", "hasta": "2024-04-01"})
        href = enlace(pagina.content.decode(), "Siguiente")
        self.assertTrue(conserva_filtros(href))

    def test_cp40_page_una_vez(self):
        self._filas_de_paginacion()
        ana = Client()
        ana.force_login(self.ana)
        pagina = ana.get(reverse("listado"), {"estado": "abierta", "desde": "2024-04-01", "hasta": "2024-04-01"})
        href = enlace(pagina.content.decode(), "Siguiente")
        self.assertEqual(href.count("page="), 1)

    def test_cp41_anterior_reemplaza_page(self):
        self._filas_de_paginacion()
        ana = Client()
        ana.force_login(self.ana)
        pagina = ana.get(reverse("listado"), {"estado": "abierta", "desde": "2024-04-01", "hasta": "2024-04-01"})
        href = enlace(pagina.content.decode(), "Siguiente")
        siguiente = ana.get(href)
        href_ant = enlace(siguiente.content.decode(), "Anterior")
        self.assertEqual(href_ant.count("page="), 1)
        self.assertIn("page=1", href_ant)
        self.assertTrue(conserva_filtros(href_ant))

    def test_cp42_limpiar(self):
        ana = Client()
        ana.force_login(self.ana)
        crudo = ana.get(reverse("listado")).content.decode()
        self.assertTrue('href="/">Limpiar' in crudo or 'class="enlace-boton" href="/"' in crudo)

    def _filas_de_paginacion(self):
        for numero in range(1, 12):
            Solicitud.objects.create(
                titulo=f"PAG-{numero:02d}", propietario=self.ana, fecha=date(2024, 4, 1), estado="abierta",
            )

    def test_cp45_login_valido(self):
        csrf = Client(enforce_csrf_checks=True)
        csrf.get(reverse("login"))
        token = csrf.cookies["csrftoken"].value
        entrada = csrf.post(reverse("login"), {
            "username": "ana", "password": CLAVE, "csrfmiddlewaretoken": token,
        })
        self.assertEqual(entrada.status_code, 302)
        self.assertEqual(entrada["Location"], "/")
        self.assertEqual(csrf.get(reverse("listado")).status_code, 200)

    def test_cp46_login_invalido(self):
        csrf = Client(enforce_csrf_checks=True)
        csrf.get(reverse("login"))
        token = csrf.cookies["csrftoken"].value
        fallo = csrf.post(reverse("login"), {
            "username": "ana", "password": "clave-incorrecta-2026", "csrfmiddlewaretoken": token,
        })
        self.assertEqual(fallo.status_code, 200)
        self.assertEqual(csrf.get(reverse("listado")).status_code, 302)

    def test_cp47_logout_post(self):
        sesion = Client(enforce_csrf_checks=True)
        sesion.force_login(self.ana)
        sesion.get(reverse("listado"))
        token = sesion.cookies["csrftoken"].value
        fuera = sesion.post(reverse("logout"), {"csrfmiddlewaretoken": token})
        self.assertEqual(fuera.status_code, 302)
        self.assertEqual(sesion.get(reverse("listado")).status_code, 302)

    def test_cp48_logout_get(self):
        sesion = Client()
        sesion.force_login(self.ana)
        self.assertEqual(sesion.get(reverse("logout")).status_code, 405)
        self.assertEqual(sesion.get(reverse("listado")).status_code, 200)


class PruebasDeSiembra(TestCase):
    def fijar_clave(self, valor):
        previo = getpass.getpass
        getpass.getpass = lambda *args, **kwargs: valor

        def restaurar():
            getpass.getpass = previo

        self.addCleanup(restaurar)

    def test_cp49_doce_por_usuario(self):
        self.fijar_clave(CLAVE)
        call_command("sembrar_demo", traceback=True, stdout=StringIO())
        self.assertEqual(Solicitud.objects.filter(propietario__username="ana").count(), 12)
        self.assertEqual(Solicitud.objects.filter(propietario__username="bruno").count(), 12)

    def test_cp50_conserva_claves(self):
        User = get_user_model()
        self.fijar_clave(CLAVE)
        call_command("sembrar_demo", traceback=True, stdout=StringIO())
        hash_ana = User.objects.get(username="ana").password
        hash_bruno = User.objects.get(username="bruno").password
        self.fijar_clave("OtraClave-Distinta-2026")
        call_command("sembrar_demo", traceback=True, stdout=StringIO())
        self.assertEqual(User.objects.get(username="ana").password, hash_ana)
        self.assertEqual(User.objects.get(username="bruno").password, hash_bruno)

    def test_cp51_clave_corta(self):
        User = get_user_model()
        usuarios = User.objects.count()
        solicitudes = Solicitud.objects.count()
        self.fijar_clave("1234567")
        with self.assertRaises(CommandError):
            call_command("sembrar_demo", traceback=True)
        self.assertEqual(User.objects.count(), usuarios)
        self.assertEqual(Solicitud.objects.count(), solicitudes)


class PruebasDeClave(SimpleTestCase):
    def test_cp43_sin_clave(self):
        entorno = os.environ.copy()
        entorno.pop("DJANGO_SECRET_KEY", None)
        proc = subprocess.run(
            [sys.executable, str(BASE / "manage.py"), "check"],
            cwd=BASE, env=entorno, capture_output=True, text=True,
        )
        salida = proc.stderr + proc.stdout
        self.assertIn("ImproperlyConfigured", salida)
        self.assertIn("DJANGO_SECRET_KEY", salida)

    def test_cp44_archivos(self):
        self.assertFalse((BASE / ".env").exists())
        self.assertTrue((BASE / ".env.example").exists())
        self.assertTrue((BASE / "db.sqlite3").exists())
        ignore = (BASE / ".gitignore").read_text(encoding="utf-8")
        self.assertIn(".env", ignore)
        self.assertIn("*.sqlite3", ignore)
        self.assertIn("!.env.example", ignore)
        settings = (BASE / "config" / "settings.py").read_text(encoding="utf-8")
        self.assertIn('os.environ.get("DJANGO_SECRET_KEY"', settings)
        self.assertNotIn("dotenv", settings)

    def test_cp44_indice_git(self):
        if not (BASE / ".git").exists():
            self.skipTest("Esta carpeta no tiene directorio .git; el índice no se comprobó.")
