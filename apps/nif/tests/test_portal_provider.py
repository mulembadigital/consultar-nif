"""Testes do parser do Portal do Contribuinte."""
from django.test import SimpleTestCase

from apps.nif.providers.base import NifNotFound, NifProviderUnavailable
from apps.nif.providers.portal import parse_portal_html

HTML_ENCONTRADO_EMPRESA = """
<html><body>
<div id="panelNIF_content">
  <div class="form-group">
    <label class="col-sm-6 control-label bold"> NIF: </label>
    <div class="col-sm-6"><label id="taxPayerNidId" class="control-label">5000088927</label></div>
  </div>
  <div class="form-group">
    <label class="col-sm-6 control-label bold"> Nome: </label>
    <div class="col-sm-6"><label class="control-label">ANGOHOST - PRESTAÇAO DE SERVIÇOS, LDA</label></div>
  </div>
  <div class="form-group">
    <label class="col-sm-6 control-label bold"> Tipo: </label>
    <div class="col-sm-6"><label class="control-label">COLECTIVO - Empresa</label></div>
  </div>
  <div class="form-group">
    <label class="col-sm-6 control-label bold"> Estado: </label>
    <div class="col-sm-6"><label class="control-label">Activo</label></div>
  </div>
  <div class="form-group">
    <label class="col-sm-6 control-label bold"> Inadimplente: </label>
    <div class="col-sm-6"><label class="control-label">Sim</label></div>
  </div>
  <div class="form-group">
    <label class="col-sm-6 control-label bold"> Regime de IVA: </label>
    <div class="col-sm-6"><label class="control-label">Regime de Exclusão (Não factura IVA)</label></div>
  </div>
  <div class="form-group">
    <label class="col-sm-6 control-label bold"> <!--Indicador de Não Residente:--></label>
    <div class="col-sm-6"><label class="control-label">Residente Fiscal</label></div>
  </div>
</div>
</body></html>
"""

HTML_ENCONTRADO_SINGULAR = """
<html><body><div id="panelNIF_content">
  <div class="form-group">
    <label class="control-label bold"> NIF: </label>
    <div><label id="taxPayerNidId" class="control-label">006887386BE049</label></div>
  </div>
  <div class="form-group">
    <label class="control-label bold"> Nome: </label>
    <div><label class="control-label">FRANCISCO JAMBA JOSÉ</label></div>
  </div>
  <div class="form-group">
    <label class="control-label bold"> Tipo: </label>
    <div><label class="control-label">SINGULAR</label></div>
  </div>
  <div class="form-group">
    <label class="control-label bold"> Estado: </label>
    <div><label class="control-label">Activo</label></div>
  </div>
  <div class="form-group">
    <label class="control-label bold"> Inadimplente: </label>
    <div><label class="control-label">Não</label></div>
  </div>
  <div class="form-group">
    <label class="control-label bold"> Regime de IVA: </label>
    <div><label class="control-label">Sem actividade em IVA (Não factura IVA)</label></div>
  </div>
  <div class="form-group">
    <label class="control-label bold"> <!--Indicador de Não Residente:--></label>
    <div><label class="control-label">Residente Fiscal</label></div>
  </div>
</div></body></html>
"""

HTML_NAO_ENCONTRADO = """
<html><body>
<script>
$(function(){PrimeFaces.cw('Growl','widget_j_id_2x_j_id_36',{id:'j_id_2x:j_id_36',
sticky:false,life:6000,escape:true,
msgs:[{summary:"",detail:"NIF não encontrado",severity:'warn'}]});});
</script>
</body></html>
"""

HTML_SEM_PAINEL = "<html><body><p>Manutenção</p></body></html>"


class ParsePortalHtmlTests(SimpleTestCase):
    def test_empresa_extrai_todos_os_campos(self):
        resultado = parse_portal_html(HTML_ENCONTRADO_EMPRESA)
        self.assertEqual(resultado.nif, "5000088927")
        self.assertEqual(resultado.nome, "ANGOHOST - PRESTAÇAO DE SERVIÇOS, LDA")
        self.assertEqual(resultado.tipo, "COLECTIVO - Empresa")
        self.assertTrue(resultado.is_empresa)
        self.assertEqual(resultado.estado, "Activo")
        self.assertEqual(resultado.regime_iva, "Regime de Exclusão (Não factura IVA)")
        self.assertEqual(resultado.residencia_fiscal, "Residente Fiscal")
        self.assertEqual(resultado.inadimplente, "Sim")

    def test_singular_nao_e_empresa(self):
        resultado = parse_portal_html(HTML_ENCONTRADO_SINGULAR)
        self.assertEqual(resultado.nif, "006887386BE049")
        self.assertFalse(resultado.is_empresa)
        self.assertEqual(resultado.natureza, "Pessoa singular")
        self.assertEqual(resultado.estado, "Activo")

    def test_nao_encontrado_levanta_nif_not_found(self):
        with self.assertRaises(NifNotFound) as ctx:
            parse_portal_html(HTML_NAO_ENCONTRADO)
        self.assertIn("NIF não encontrado", str(ctx.exception))

    def test_resposta_inesperada_levanta_indisponivel(self):
        with self.assertRaises(NifProviderUnavailable):
            parse_portal_html(HTML_SEM_PAINEL)
