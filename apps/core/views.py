from django.db import connection
from django.http import JsonResponse
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView


class HealthView(APIView):
    """Verificação de saúde (usada por smoke tests de deploy e rollback)."""

    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(
        auth=[],
        summary="Health check",
        responses=inline_serializer(
            "Health",
            {
                "status": serializers.CharField(),
                "database": serializers.CharField(),
            },
        ),
    )
    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except Exception:
            return Response(
                {"status": "error", "database": "unavailable"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response({"status": "ok", "database": "ok"})


class ThrottledTokenObtainPairView(TokenObtainPairView):
    """Login com limite de tentativas mais restrito (mitiga força bruta)."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"


# Handlers JSON para erros fora do DRF (rotas inexistentes, erros de middleware etc.)
def bad_request(request, exception=None):
    return JsonResponse({"detail": "Requisição inválida."}, status=400)


def permission_denied(request, exception=None):
    return JsonResponse({"detail": "Acesso negado."}, status=403)


def not_found(request, exception=None):
    return JsonResponse({"detail": "Recurso não encontrado."}, status=404)


def server_error(request):
    return JsonResponse({"detail": "Erro interno do servidor."}, status=500)
