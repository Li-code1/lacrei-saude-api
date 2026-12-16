from rest_framework import serializers

from apps.core.fields import SanitizedCharField
from apps.core.validators import validate_contact
from apps.professionals.models import Professional


class ProfessionalSerializer(serializers.ModelSerializer):
    social_name = SanitizedCharField(min_length=2, max_length=120)
    profession = SanitizedCharField(min_length=2, max_length=80)
    address = SanitizedCharField(min_length=5, max_length=255)
    contact = SanitizedCharField(max_length=120, validators=[validate_contact])

    class Meta:
        model = Professional
        fields = [
            "id",
            "social_name",
            "profession",
            "address",
            "contact",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
