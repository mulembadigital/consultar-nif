from .api import api_consulta_nif
from .consulta import consulta_view
from .documentacao import documentacao_view
from .health import healthz_view
from .seo import llms_txt, robots_txt, sitemap_xml

__all__ = [
    "api_consulta_nif",
    "consulta_view",
    "documentacao_view",
    "healthz_view",
    "llms_txt",
    "robots_txt",
    "sitemap_xml",
]
