import logging
import re
import time
import uuid

logger = logging.getLogger("lacrei.access")

_REQUEST_ID = re.compile(r"^[A-Za-z0-9-]{1,64}$")


class AccessLogMiddleware:
    """Log de acesso: método, caminho, status, duração, usuário (id) e IP.

    Não registra query string, corpo nem cabeçalhos (evita vazar tokens e dados pessoais).
    Propaga/gera `X-Request-ID` para rastreabilidade.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        started = time.monotonic()
        incoming = request.headers.get("X-Request-ID", "")
        request_id = incoming if _REQUEST_ID.match(incoming) else uuid.uuid4().hex

        response = self.get_response(request)

        duration_ms = (time.monotonic() - started) * 1000
        user = getattr(request, "user", None)
        user_id = user.pk if user is not None and user.is_authenticated else "-"
        level = (
            logging.ERROR
            if response.status_code >= 500
            else (logging.WARNING if response.status_code >= 400 else logging.INFO)
        )
        logger.log(
            level,
            "%s %s -> %s (%.1f ms) user=%s ip=%s rid=%s",
            request.method,
            request.path,
            response.status_code,
            duration_ms,
            user_id,
            request.META.get("REMOTE_ADDR", "-"),
            request_id,
        )
        response["X-Request-ID"] = request_id
        return response
