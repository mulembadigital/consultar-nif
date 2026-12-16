"""Provedor: Portal do Contribuinte (AGT/Minfin) — consulta pública, sem credenciais.

O portal é uma aplicação JSF/PrimeFaces. O fluxo consiste em:
1. GET à página de consulta para obter o `javax.faces.ViewState`;
2. POST do formulário com o NIF no campo `j_id_2x:txtNIFNumber`;
3. Parse do painel de resultado (`#panelNIF`) ou da mensagem de erro (growl PrimeFaces).

O parsing usa seletores estruturais tolerantes (ids/labels) documentados no código.
"""
from __future__ import annotations

import logging
import re
from urllib.parse import urljoin

import requests
import urllib3
from bs4 import BeautifulSoup, Comment

from .base import NifNotFound, NifProviderUnavailable, NifResult

logger = logging.getLogger("apps.nif")

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

CAMPO_NIF = "j_id_2x:txtNIFNumber"
BOTAO_CONSULTAR = "j_id_2x:j_id_34"


class PortalContribuinteProvider:
    name = "portal_contribuinte"

    def __init__(self, page_url: str, timeout: int = 30, verify_tls: bool = True, session=None):
        self.page_url = page_url
        self.timeout = timeout
        self.verify_tls = verify_tls
        self.session = session or requests.Session()
        if not verify_tls:
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    # ── HTTP ────────────────────────────────────────────────────────────────
    def _headers(self, referer: str | None = None) -> dict:
        headers = {"User-Agent": USER_AGENT, "Accept-Language": "pt-PT,pt;q=0.9"}
        if referer:
            headers["Referer"] = referer
            headers["Origin"] = self._origin(referer)
        return headers

    @staticmethod
    def _origin(url: str) -> str:
        match = re.match(r"^(https?://[^/]+)", url)
        return match.group(1) if match else ""

    def _submeter(self, nif: str) -> str:
        try:
            response = self.session.get(
                self.page_url,
                headers=self._headers(),
                timeout=self.timeout,
                verify=self.verify_tls,
            )
        except requests.RequestException as exc:
            raise NifProviderUnavailable(f"Falha ao contactar o portal: {exc}") from exc

        if response.status_code != 200:
            raise NifProviderUnavailable(
                f"Portal respondeu HTTP {response.status_code} no formulário."
            )

        soup = BeautifulSoup(response.text, "html.parser")
        campo_view_state = soup.find("input", attrs={"name": "javax.faces.ViewState"})
        if not campo_view_state or not campo_view_state.get("value"):
            raise NifProviderUnavailable("ViewState em falta na página do portal.")

        form = soup.find("form", attrs={"id": "j_id_2x"})
        action = form.get("action") if form and form.get("action") else "/consultar-headNifId-do-contribuinte"
        post_url = urljoin(self.page_url, action)

        data = {
            "j_id_2x_SUBMIT": "1",
            "javax.faces.ViewState": campo_view_state["value"],
            CAMPO_NIF: nif,
            BOTAO_CONSULTAR: BOTAO_CONSULTAR,
        }
        try:
            response = self.session.post(
                post_url,
                data=data,
                headers=self._headers(referer=self.page_url),
                timeout=self.timeout,
                verify=self.verify_tls,
            )
        except requests.RequestException as exc:
            raise NifProviderUnavailable(f"Falha ao submeter consulta ao portal: {exc}") from exc

        if response.status_code != 200:
            raise NifProviderUnavailable(
                f"Portal respondeu HTTP {response.status_code} à consulta."
            )
        return response.text

    # ── API pública ──────────────────────────────────────────────────────────
    def lookup(self, nif: str) -> NifResult:
        html = self._submeter(nif)
        return parse_portal_html(html, nif_esperado=nif, provider_name=self.name)


# ── Parsing ─────────────────────────────────────────────────────────────────
def _clean(texto: str) -> str:
    return re.sub(r"\s+", " ", texto or "").strip()


def _extrair_mensagem_growl(html: str) -> str:
    """Mensagens PrimeFaces: msgs:[{summary:"",detail:"NIF não encontrado",severity:'warn'}]."""
    match = re.search(r'detail\s*:\s*"([^"]+)"', html)
    if not match:
        match = re.search(r"detail\s*:\s*'([^']+)'", html)
    return _clean(match.group(1)) if match else ""


def _mapear_campos(html: str) -> dict[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    painel = soup.find(id="panelNIF_content") or soup.find(id="panelNIF")
    if painel is None:
        return {}

    for comentario in painel.find_all(string=lambda t: isinstance(t, Comment)):
        comentario.extract()

    campos: dict[str, str] = {}
    for grupo in painel.select("div.form-group"):
        labels = grupo.find_all("label")
        if len(labels) < 2:
            continue
        rotulo = _clean(labels[0].get_text(" ", strip=True)).rstrip(":").strip().lower()
        valor_el = labels[-1]
        valor = _clean(valor_el.get_text(" ", strip=True))
        if not rotulo:
            # O rótulo "Residência" vem dentro de um comentário HTML no portal.
            if "residente" in valor.lower():
                rotulo = "residência fiscal"
            else:
                continue
        if rotulo.startswith("nif"):
            chave = "nif"
        elif rotulo.startswith("nome"):
            chave = "nome"
        elif rotulo.startswith("tipo"):
            chave = "tipo"
        elif rotulo.startswith("estado"):
            chave = "estado"
        elif rotulo.startswith("inadimplente"):
            chave = "inadimplente"
        elif "iva" in rotulo:
            chave = "regime_iva"
        elif "residente" in rotulo or "resid" in rotulo:
            chave = "residencia_fiscal"
        else:
            continue
        if valor:
            campos[chave] = valor
    return campos


def _deduzir_empresa(tipo: str) -> bool | None:
    texto = (tipo or "").upper()
    if "COLECTIVO" in texto or "EMPRESA" in texto or "SOCIEDADE" in texto:
        return True
    if "SINGULAR" in texto:
        return False
    return None


def parse_portal_html(html: str, nif_esperado: str = "", provider_name: str = "portal_contribuinte") -> NifResult:
    campos = _mapear_campos(html)
    if not campos:
        mensagem = _extrair_mensagem_growl(html)
        if mensagem:
            texto = mensagem.lower()
            if "não encontrado" in texto or "nao encontrado" in texto or "inexistente" in texto:
                raise NifNotFound(mensagem)
            raise NifProviderUnavailable(f"Portal devolveu mensagem: {mensagem}")
        raise NifProviderUnavailable("Resposta do portal sem painel de resultado.")

    nif = campos.get("nif") or nif_esperado
    tipo = campos.get("tipo", "")
    return NifResult(
        nif=nif,
        nome=campos.get("nome", ""),
        tipo=tipo,
        is_empresa=_deduzir_empresa(tipo),
        estado=campos.get("estado", ""),
        regime_iva=campos.get("regime_iva", ""),
        residencia_fiscal=campos.get("residencia_fiscal", ""),
        inadimplente=campos.get("inadimplente", ""),
        provider=provider_name,
    )
