"""Testes do serviço de consulta de NIF."""
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase

from apps.nif.models import ConsultaNif
from apps.nif.providers import (
    NifInvalid,
    NifNotFound,
    NifProviderUnavailable,
    NifResult,
)
from apps.nif.services import consultar_nif, normalizar_nif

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
        self.chamadas = 0

    def lookup(self, nif):
        self.chamadas += 1
        if self.erro:
            raise self.erro
        return self.resultado or NifResult(nif=nif, nome="Teste", provider=self.name)


class NormalizarNifTests(TestCase):
    def test_limpa_espacos_e_maiusculas(self):
        self.assertEqual(normalizar_nif(" 006887386be049 "), "006887386BE049")

    def test_rejeita_curto_ou_vazio(self):
        for valor in ["", "123", "abc-123", "12345678"]:
            with self.assertRaises(NifInvalid):
                normalizar_nif(valor)


class ConsultarNifServiceTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_sucesso_regista_e_usa_cache(self):
        provider = FakeProvider(resultado=RESULTADO)

        resultado, from_cache = consultar_nif("500 008 8927", provider=provider)
        self.assertEqual(resultado.nome, RESULTADO.nome)
        self.assertFalse(from_cache)
        self.assertEqual(provider.chamadas, 1)

        resultado2, from_cache2 = consultar_nif("5000088927", provider=provider)
        self.assertTrue(from_cache2)
        self.assertEqual(provider.chamadas, 1)
        self.assertEqual(resultado2.nif, RESULTADO.nif)

        registos = ConsultaNif.objects.all()
        self.assertEqual(registos.count(), 2)
        self.assertTrue(registos.exclude(from_cache=True).get().encontrado)

    def test_nao_encontrado_cacheado(self):
        provider = FakeProvider(erro=NifNotFound("NIF não encontrado"))

        with self.assertRaises(NifNotFound):
            consultar_nif("0000000000", provider=provider)
        with self.assertRaises(NifNotFound):
            consultar_nif("0000000000", provider=provider)

        self.assertEqual(provider.chamadas, 1)
        self.assertEqual(ConsultaNif.objects.count(), 2)

    def test_indisponivel_nao_fica_em_cache(self):
        provider = FakeProvider(erro=NifProviderUnavailable("timeout"))

        for _ in range(2):
            with self.assertRaises(NifProviderUnavailable):
                consultar_nif("5000088927", provider=provider)

        self.assertEqual(provider.chamadas, 2)

    def test_sem_cache_ignora_cache(self):
        provider = FakeProvider(resultado=RESULTADO)
        consultar_nif("5000088927", provider=provider)
        consultar_nif("5000088927", provider=provider, usar_cache=False)
        self.assertEqual(provider.chamadas, 2)

    @patch("apps.nif.services.get_provider")
    def test_usa_provider_por_omissao(self, mock_get_provider):
        mock_get_provider.return_value = FakeProvider(resultado=RESULTADO)
        resultado, _ = consultar_nif("5000088927")
        self.assertEqual(resultado.nome, RESULTADO.nome)
        mock_get_provider.assert_called_once()
