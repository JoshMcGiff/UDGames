"""udgames - a language-independent rule-bank engine for minimal-pair grammar checking over Universal Dependencies.

Public API: check(pack, text) -> a JSON object (docs/api/check-response.schema.json)."""
from .api import API_VERSION, check, info

__version__ = '0.1.0'           # keep in step with pyproject.toml
__all__ = ['check', 'info', 'API_VERSION', '__version__']
