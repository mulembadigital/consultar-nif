"""Contrato e exceções dos provedores de consulta de NIF."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Protocol


class NifError(Exception):
    """Erro base de consulta de NIF."""


class NifInvalid(NifError):
    """O NIF não tem um formato aceitável (9–15 caracteres alfanuméricos)."""


class NifNotFound(NifError):
    """A fonte confirmou que o NIF não existe."""


class NifProviderUnavailable(NifError):
    """Não foi possível obter resposta da fonte (rede, erro do servidor, etc.)."""


@dataclass(frozen=True)
class NifResult:
    nif: str
    nome: str
    tipo: str = ""
    is_empresa: bool | None = None
    estado: str = ""
    regime_iva: str = ""
    residencia_fiscal: str = ""
    inadimplente: str = ""
    provider: str = ""
    extra: dict = field(default_factory=dict)

    @property
    def natureza(self) -> str:
        if self.is_empresa is True:
            return "Empresa"
        if self.is_empresa is False:
            return "Pessoa singular"
        return ""

    def as_dict(self) -> dict:
        return asdict(self)


class NifProvider(Protocol):
    name: str

    def lookup(self, nif: str) -> NifResult:  # pragma: no cover - protocolo
        ...
