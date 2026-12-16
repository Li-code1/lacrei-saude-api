from django.db.models import Q
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework.decorators import action
from rest_framework.viewsets import ModelViewSet

from apps.appointments.serializers import AppointmentSerializer
from apps.professionals.models import Professional
from apps.professionals.serializers import ProfessionalSerializer


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter("search", str, description="Busca por nome social ou profissão.")
        ]
    )
)
class ProfessionalViewSet(ModelViewSet):
    """CRUD de pessoas profissionais da saúde."""

    serializer_class = ProfessionalSerializer
    queryset = Professional.objects.all()

    def get_queryset(self):
        queryset = super().get_queryset()
        search = (self.request.query_params.get("search") or "").strip()
        if search:
            # ORM parametrizado: o termo nunca é concatenado em SQL.
            queryset = queryset.filter(
                Q(social_name__icontains=search) | Q(profession__icontains=search)
            )
        return queryset

    @extend_schema(responses=AppointmentSerializer(many=True))
    @action(detail=True, methods=["get"], url_path="appointments")
    def appointments(self, request, pk=None):
        """Lista as consultas de uma pessoa profissional (busca pelo ID dela)."""
        professional = self.get_object()
        queryset = professional.appointments.select_related("professional").order_by("date", "id")
        page = self.paginate_queryset(queryset)
        serializer = AppointmentSerializer(page, many=True, context=self.get_serializer_context())
        return self.get_paginated_response(serializer.data)
