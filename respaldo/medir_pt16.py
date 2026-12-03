"""Mide el detalle ajeno y los casos vecinos. No forma parte de la suite."""
import os
import unittest

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.test import Client, TestCase
from django.test.runner import DiscoverRunner
from django.urls import reverse

from solicitudes.models import Solicitud


class Medicion(TestCase):
    @classmethod
    def setUpTestData(cls):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        cls.ana = User.objects.create_user(username="ana", password="PlanLocal-2026x")
        cls.bruno = User.objects.create_user(username="bruno", password="PlanLocal-2026x")
        cls.propia = Solicitud.objects.create(
            titulo="Propia", descripcion="Descripcion propia",
            propietario=cls.ana, estado=Solicitud.Estado.ABIERTA,
        )
        cls.ajena = Solicitud.objects.create(
            titulo="Ajena", descripcion="Descripcion ajena",
            propietario=cls.bruno, estado=Solicitud.Estado.ABIERTA,
        )

    def test_pt16_y_vecinos(self):
        anon = Client()
        bruno = Client()
        ana = Client()
        bruno.force_login(self.bruno)
        ana.force_login(self.ana)

        detalle_ajeno = bruno.get(reverse("detalle", args=[self.propia.pk]))
        cuerpo = detalle_ajeno.content.decode()
        print(
            f"PT-16 detalle ajeno: status={detalle_ajeno.status_code} "
            f"ve_titulo={'Propia' in cuerpo}"
        )

        detalle_propio = ana.get(reverse("detalle", args=[self.propia.pk]))
        print(
            f"CP-26 detalle propio: status={detalle_propio.status_code} "
            f"ve_titulo={'Propia' in detalle_propio.content.decode()}"
        )

        anonimo = anon.get(reverse("detalle", args=[self.propia.pk]))
        print(f"CP-02 anonimo detalle: status={anonimo.status_code} location={anonimo.get('Location', '')}")

        inexistente = ana.get(reverse("detalle", args=[999999]))
        print(f"CP-27 id inexistente: status={inexistente.status_code}")

        cierre = bruno.post(reverse("cerrar", args=[self.propia.pk]))
        self.propia.refresh_from_db()
        print(f"CP-24 cierre ajeno POST: status={cierre.status_code} estado={self.propia.estado}")

        por_get = Solicitud.objects.create(
            titulo="Cierre-get", propietario=self.ana, estado=Solicitud.Estado.ABIERTA,
        )
        ana.get(reverse("cerrar", args=[por_get.pk]))
        por_get.refresh_from_db()
        print(f"CP-28 cierre GET dueno: estado={por_get.estado}")

        de_get = Solicitud.objects.create(
            titulo="De-ana-get", propietario=self.ana, estado=Solicitud.Estado.ABIERTA,
        )
        cierre_get = bruno.get(reverse("cerrar", args=[de_get.pk]))
        de_get.refresh_from_db()
        print(f"CP-25 cierre ajeno GET: status={cierre_get.status_code} estado={de_get.estado}")

        propio = Solicitud.objects.create(
            titulo="Cierre-post", propietario=self.ana, estado=Solicitud.Estado.ABIERTA,
        )
        post = ana.post(reverse("cerrar", args=[propio.pk]), follow=True)
        propio.refresh_from_db()
        print(
            f"CP-29 POST dueno: estado={propio.estado} "
            f"mensajes={post.content.decode().count('Solicitud cerrada.')}"
        )
        repetido = ana.post(reverse("cerrar", args=[propio.pk]), follow=True)
        propio.refresh_from_db()
        print(
            f"CP-36 segundo POST: estado={propio.estado} "
            f"mensajes={repetido.content.decode().count('Solicitud cerrada.')}"
        )


def main():
    runner = DiscoverRunner(verbosity=0, interactive=False)
    runner.setup_test_environment()
    old = runner.setup_databases()
    try:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(Medicion)
        unittest.TextTestRunner(verbosity=0).run(suite)
    finally:
        runner.teardown_databases(old)
        runner.teardown_test_environment()


if __name__ == "__main__":
    main()
