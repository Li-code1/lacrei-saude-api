from rest_framework import serializers

from apps.core.sanitizers import sanitize_text


class SanitizedCharField(serializers.CharField):
    """CharField que sanitiza o texto ANTES de rodar os validadores (tamanho, etc.)."""

    def to_internal_value(self, data):
        value = sanitize_text(super().to_internal_value(data))
        if not value and not self.allow_blank:
            self.fail("blank")
        return value
