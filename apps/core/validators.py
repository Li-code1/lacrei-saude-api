import re

from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator

_email_validator = EmailValidator()
_PHONE_ALLOWED = re.compile(r"^\+?[\d\s().-]+$")


def validate_contact(value: str) -> None:
    """Aceita e-mail válido ou telefone (10 a 13 dígitos, com DDI/DDD opcionais)."""
    if "@" in value:
        _email_validator(value)
        return
    digits = re.sub(r"\D", "", value)
    if not _PHONE_ALLOWED.match(value) or not 10 <= len(digits) <= 13:
        raise ValidationError(
            "Informe um e-mail válido ou um telefone com DDD (ex.: (11) 98765-4321)."
        )
