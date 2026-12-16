"""Sanitização de entradas de texto.

Defesa em profundidade: o ORM do Django já parametriza as consultas (proteção
contra SQL Injection), e aqui removemos HTML/scripts e caracteres de controle
antes de persistir qualquer texto, reduzindo risco de XSS armazenado.
"""

import re
import unicodedata

from django.utils.html import strip_tags

_SCRIPT_STYLE = re.compile(r"<\s*(script|style)\b[^>]*>.*?<\s*/\s*\1\s*>", re.I | re.S)
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_WHITESPACE = re.compile(r"\s+")


def sanitize_text(value: str) -> str:
    """Normaliza Unicode, remove HTML/scripts, caracteres de controle e espaços extras."""
    value = unicodedata.normalize("NFC", value)
    value = _CONTROL_CHARS.sub("", value)
    value = _SCRIPT_STYLE.sub("", value)
    value = strip_tags(value)
    value = value.replace("<", "").replace(">", "")
    return _WHITESPACE.sub(" ", value).strip()
