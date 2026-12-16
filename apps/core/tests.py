from unittest import mock

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from rest_framework import status
from rest_framework.test import APITestCase

from apps.core.sanitizers import sanitize_text
from apps.core.validators import validate_contact

User = get_user_model()


class SanitizerTests(SimpleTestCase):
    def test_removes_html_and_scripts(self):
        raw = "<script>alert(1)</script>Ana <b>Lima</b>"
        self.assertEqual(sanitize_text(raw), "Ana Lima")

    def test_removes_control_chars_and_extra_spaces(self):
        self.assertEqual(sanitize_text("  Dra.\x00   Maria \n Souza  "), "Dra. Maria Souza")

    def test_removes_stray_angle_brackets(self):
        self.assertNotIn("<", sanitize_text("a <b"))

    def test_validate_contact(self):
        validate_contact("ana@example.com")
        validate_contact("(11) 98765-4321")
        validate_contact("+55 11 98765-4321")
        for invalid in ["abc", "123", "ana@", "(11) 9876-ABCD"]:
            with self.subTest(value=invalid), self.assertRaises(Exception):  # noqa: B017
                validate_contact(invalid)


class HealthAndErrorsTests(APITestCase):
    def test_health_is_public_and_json(self):
        response = self.client.get("/api/v1/health/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), {"status": "ok", "database": "ok"})
        self.assertIn("application/json", response["Content-Type"])

    def test_health_returns_503_when_database_is_down(self):
        with mock.patch("apps.core.views.connection.cursor", side_effect=Exception("db down")):
            response = self.client.get("/api/v1/health/")
        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

    def test_unknown_route_returns_json_404(self):
        response = self.client.get("/api/v1/nao-existe/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("application/json", response["Content-Type"])
        self.assertIn("detail", response.json())

    def test_unhandled_exception_returns_json_500_and_logs(self):
        user = User.objects.create_user("staff", password="x-Strong-pass-123", is_staff=True)
        self.client.force_authenticate(user)
        with (
            mock.patch(
                "apps.professionals.views.ProfessionalViewSet.list",
                side_effect=RuntimeError("boom"),
            ),
            self.assertLogs("lacrei.errors", level="ERROR"),
        ):
            response = self.client.get("/api/v1/professionals/")
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(response.json(), {"detail": "Erro interno do servidor."})


class AuthTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("maria", password="S3nha-forte-123")

    def test_obtain_token_with_valid_credentials(self):
        response = self.client.post(
            "/api/v1/auth/token/",
            {"username": "maria", "password": "S3nha-forte-123"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.json())
        self.assertIn("refresh", response.json())

    def test_obtain_token_with_invalid_credentials_returns_401(self):
        response = self.client.post(
            "/api/v1/auth/token/", {"username": "maria", "password": "errada"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_obtain_token_missing_fields_returns_400(self):
        response = self.client.post("/api/v1/auth/token/", {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_refresh_token(self):
        tokens = self.client.post(
            "/api/v1/auth/token/",
            {"username": "maria", "password": "S3nha-forte-123"},
            format="json",
        ).json()
        response = self.client.post(
            "/api/v1/auth/token/refresh/", {"refresh": tokens["refresh"]}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.json())

    def test_bearer_token_grants_access_and_invalid_token_is_401(self):
        tokens = self.client.post(
            "/api/v1/auth/token/",
            {"username": "maria", "password": "S3nha-forte-123"},
            format="json",
        ).json()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        self.assertEqual(self.client.get("/api/v1/professionals/").status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer token.invalido.aqui")
        self.assertEqual(self.client.get("/api/v1/professionals/").status_code, 401)


class AccessLogAndCorsTests(APITestCase):
    def test_access_log_is_written_without_query_string(self):
        with self.assertLogs("lacrei.access", level="INFO") as captured:
            response = self.client.get("/api/v1/health/?token=segredo")
        line = captured.output[0]
        self.assertIn("GET /api/v1/health/ -> 200", line)
        self.assertNotIn("segredo", line)
        self.assertIn("X-Request-ID", response)

    def test_unauthorized_requests_are_logged_as_warning(self):
        with self.assertLogs("lacrei.access", level="WARNING") as captured:
            self.client.get("/api/v1/professionals/")
        self.assertIn("-> 401", captured.output[0])

    def test_request_id_is_propagated_or_replaced(self):
        ok = self.client.get("/api/v1/health/", HTTP_X_REQUEST_ID="abc-123")
        self.assertEqual(ok["X-Request-ID"], "abc-123")
        bad = self.client.get("/api/v1/health/", HTTP_X_REQUEST_ID="<script>x</script>")
        self.assertNotEqual(bad["X-Request-ID"], "<script>x</script>")

    def test_cors_allows_configured_origin_only(self):
        allowed = self.client.options(
            "/api/v1/professionals/",
            HTTP_ORIGIN="http://localhost:3000",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
        )
        self.assertEqual(allowed["Access-Control-Allow-Origin"], "http://localhost:3000")
        denied = self.client.options(
            "/api/v1/professionals/",
            HTTP_ORIGIN="https://site-malicioso.example",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
        )
        self.assertNotIn("Access-Control-Allow-Origin", denied)

    def test_security_headers_present(self):
        response = self.client.get("/api/v1/health/")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response["X-Frame-Options"], "DENY")

    def test_openapi_schema_is_served(self):
        response = self.client.get("/api/schema/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
