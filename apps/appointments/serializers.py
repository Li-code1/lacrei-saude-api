from django.utils import timezone
from rest_framework import serializers

from apps.appointments.models import Appointment
from apps.professionals.models import Professional


class AppointmentSerializer(serializers.ModelSerializer):
    professional = serializers.PrimaryKeyRelatedField(queryset=Professional.objects.all())
    professional_name = serializers.CharField(source="professional.social_name", read_only=True)

    class Meta:
        model = Appointment
        fields = [
            "id",
            "date",
            "professional",
            "professional_name",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_date(self, value):
        """Não permite agendar no passado (edições que mantêm a data original são aceitas)."""
        unchanged = self.instance is not None and value == self.instance.date
        if value <= timezone.now() and not unchanged:
            raise serializers.ValidationError("A data da consulta deve estar no futuro.")
        return value
