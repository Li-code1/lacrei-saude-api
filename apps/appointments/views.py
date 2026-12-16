from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework.exceptions import ValidationError
from rest_framework.viewsets import ModelViewSet

from apps.appointments.models import Appointment
from apps.appointments.serializers import AppointmentSerializer


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                "professional_id",
                int,
                description="Filtra as consultas pelo ID da pessoa profissional.",
            )
        ]
    )
)
class AppointmentViewSet(ModelViewSet):
    """CRUD de consultas + busca por ID da pessoa profissional (?professional_id=)."""

    serializer_class = AppointmentSerializer
    queryset = Appointment.objects.select_related("professional")

    def get_queryset(self):
        queryset = super().get_queryset()
        professional_id = self.request.query_params.get("professional_id")
        if professional_id is not None:
            if not professional_id.isdigit():
                raise ValidationError({"professional_id": ["Informe um ID numérico válido."]})
            queryset = queryset.filter(professional_id=int(professional_id))
        return queryset
