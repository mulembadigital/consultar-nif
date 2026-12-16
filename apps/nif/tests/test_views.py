"""Testes das vistas (página HTMX e endpoint JSON)."""
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.nif.providers import (
    NifNotFound,
    NifProviderUnavailable,
    NifResult,
)

RESULTADO = NifResult(
    nif="5000088927",
    nome="ANGOHOST - PRESTAÇÃO DE SERVIÇOS, LDA",
    tipo="COLECTIVO - Empresa",
    is_empresa=True,
    estado="Activo",
    regime_iva="Regime de Exclusão (Não factura IVA)",
    residencia_fiscal="Residente Fiscal",
    inadimplente="Sim",
    provider="portal_contribuinte",
)


class FakeProvider:
    name = "fake"

    def __init__(self, resultado=None, erro=None):
        self.resultado = resultado
        self.erro = erro

    def lookup(self, nif):
        if self.erro:
            raise self.erro
        return self.resultado or NifResult(nif=nif, nome="Teste", provider=self.name)


class ConsultaViewTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_pagina_publica(self):
        resposta = self.client.get(reverse("nif:consulta"))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Consultar NIF de contribuinte")
        self.assertContains(resposta, 'hx-post="/"')
        self.assertContains(resposta, "/api/nif/5000088927/")

    @patch("apps.nif.services.get_provider")
    def test_post_htmx_devolve_parcial_com_resultado(self, mock_get_provider):
        mock_get_provider.return_value = FakeProvider(resultado=RESULTADO)
        resposta = self.client.post(
            reverse("nif:consulta"),
            data={"nif": "5000088927"},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertTemplateUsed(resposta, "nif/partials/resultado.html")
        self.assertNotContains(resposta, "<html")
        self.assertContains(resposta, "ANGOHOST - PRESTAÇÃO DE SERVIÇOS, LDA")
        self.assertContains(resposta, "Regime de Exclusão")
        self.assertContains(resposta, "consulta em tempo real")

    @patch("apps.nif.services.get_provider")
    def test_post_htmx_nao_encontrado(self, mock_get_provider):
        mock_get_provider.return_value = FakeProvider(erro=NifNotFound("NIF não encontrado"))
        resposta = self.client.post(
            reverse("nif:consulta"),
            data={"nif": "0000000000"},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "NIF não encontrado")
        self.assertContains(resposta, "border-warning/40")

    @patch("apps.nif.services.get_provider")
    def test_post_htmx_indisponivel(self, mock_get_provider):
        mock_get_provider.return_value = FakeProvider(erro=NifProviderUnavailable("timeout"))
        resposta = self.client.post(
            reverse("nif:consulta"),
            data={"nif": "5000088927"},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Fonte temporariamente indisponível")

    def test_post_normal_renderiza_pagina_com_resultado(self):
        with patch("apps.nif.services.get_provider") as mock_get_provider:
            mock_get_provider.return_value = FakeProvider(resultado=RESULTADO)
            resposta = self.client.post(reverse("nif:consulta"), data={"nif": "5000088927"})
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "ANGOHOST - PRESTAÇÃO DE SERVIÇOS, LDA")
        self.assertContains(resposta, "Consultas recentes")
        self.assertContains(resposta, "5000088927")


class HealthzTests(TestCase):
    def test_healthz(self):
        resposta = self.client.get(reverse("nif:healthz"))
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json(), {"ok": True})


class ApiConsultaNifTests(TestCase):
    def setUp(self):
        cache.clear()

    @patch("apps.nif.services.get_provider")
    def test_200_sucesso(self, mock_get_provider):
        mock_get_provider.return_value = FakeProvider(resultado=RESULTADO)
        resposta = self.client.get(reverse("nif:api_nif", args=["5000088927"]))
        self.assertEqual(resposta.status_code, 200)
        corpo = resposta.json()
        self.assertTrue(corpo["success"])
        self.assertEqual(corpo["data"]["nome"], RESULTADO.nome)
        self.assertFalse(corpo["cached"])
        self.assertTrue(corpo["data"]["is_empresa"])

    @patch("apps.nif.services.get_provider")
    def test_segunda_chamada_vem_da_cache(self, mock_get_provider):
        mock_get_provider.return_value = FakeProvider(resultado=RESULTADO)
        self.client.get(reverse("nif:api_nif", args=["5000088927"]))
        resposta = self.client.get(reverse("nif:api_nif", args=["5000088927"]))
        self.assertTrue(resposta.json()["cached"])

    def test_422_nif_invalido(self):
        resposta = self.client.get(reverse("nif:api_nif", args=["abc"]))
        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(resposta.json()["error"], "INVALID_NIF")

    @patch("apps.nif.services.get_provider")
    def test_404_nao_encontrado(self, mock_get_provider):
        mock_get_provider.return_value = FakeProvider(erro=NifNotFound("x"))
        resposta = self.client.get(reverse("nif:api_nif", args=["0000000000"]))
        self.assertEqual(resposta.status_code, 404)
        self.assertEqual(resposta.json()["error"], "NIF_NOT_FOUND")

    @patch("apps.nif.services.get_provider")
    def test_503_indisponivel(self, mock_get_provider):
        mock_get_provider.return_value = FakeProvider(erro=NifProviderUnavailable("down"))
        resposta = self.client.get(reverse("nif:api_nif", args=["5000088927"]))
        self.assertEqual(resposta.status_code, 503)
        self.assertEqual(resposta.json()["error"], "SOURCE_UNAVAILABLE")

    @override_settings(NIF_API_KEY="segredo")
    def test_api_key_obrigatoria_quando_configurada(self):
        resposta = self.client.get(reverse("nif:api_nif", args=["5000088927"]))
        self.assertEqual(resposta.status_code, 401)
        self.assertEqual(resposta.json()["error"], "UNAUTHORIZED")

        with patch("apps.nif.services.get_provider") as mock_get_provider:
            mock_get_provider.return_value = FakeProvider(resultado=RESULTADO)
            resposta = self.client.get(
                reverse("nif:api_nif", args=["5000088927"]),
                HTTP_X_API_KEY="segredo",
            )
        self.assertEqual(resposta.status_code, 200)

    @override_settings(NIF_API_KEY="segredo")
    def test_api_key_errada(self):
        resposta = self.client.get(
            reverse("nif:api_nif", args=["5000088927"]),
            HTTP_AUTHORIZATION="Bearer errada",
        )
        self.assertEqual(resposta.status_code, 401)
