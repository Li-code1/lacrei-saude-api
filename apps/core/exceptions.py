import logging

from django.db.models import ProtectedError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger("lacrei.errors")


def api_exception_handler(exc, context):
    """Garante resposta JSON padronizada e registra erros do servidor."""
    view = context.get("view")
    view_name = view.__class__.__name__ if view else "-"

    if isinstance(exc, ProtectedError):
        return Response(
            {"detail": "Registro possui vínculos e não pode ser excluído."},
            status=status.HTTP_409_CONFLICT,
        )

    response = exception_handler(exc, context)
    if response is None:
        # Erro inesperado: registra stack trace (sem dados da requisição) e devolve JSON.
        logger.exception("Erro não tratado em %s", view_name)
        return Response(
            {"detail": "Erro interno do servidor."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    if response.status_code >= 500:
        logger.error("Erro %s em %s: %s", response.status_code, view_name, exc.__class__.__name__)
    return response
