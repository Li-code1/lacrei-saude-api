from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.appointments.models import Appointment
from apps.professionals.models import Professional

User = get_user_model()
URL = "/api/v1/professionals/"

VALID_PAYLOAD = {
    "social_name": "Dra. Alex Souza",
    "profession": "Psicóloga",
    "address": "Rua das Flores, 100 - São Paulo/SP",
    "contact": "alex@example.com",
}


class ProfessionalAPITestCase(APITestCase):
    def setUp(self):
        self.staff = User.objects.create_user("staff", password="S3nha-forte-123", is_staff=True)
        self.reader = User.objects.create_user("reader", password="S3nha-forte-123")
        self.client.force_authenticate(self.staff)

    def create_professional(self, **overrides):
        data = {**VALID_PAYLOAD, **overrides}
        return Professional.objects.create(**data)


class ProfessionalCrudTests(ProfessionalAPITestCase):
    def test_create_returns_201_and_json(self):
        response = self.client.post(URL, VALID_PAYLOAD, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("application/json", response["Content-Type"])
        body = response.json()
        self.assertEqual(body["social_name"], VALID_PAYLOAD["social_name"])
        self.assertTrue(Professional.objects.filter(pk=body["id"]).exists())

    def test_list_is_paginated(self):
        self.create_professional()
        self.create_professional(social_name="Dr. Bruno Lima")
        response = self.client.get(URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        body = response.json()
        self.assertEqual(body["count"], 2)
        self.assertEqual(len(body["results"]), 2)

    def test_search_filters_by_name_or_profession(self):
        self.create_professional()
        self.create_professional(social_name="Dr. Bruno Lima", profession="Cardiologista")
        response = self.client.get(URL, {"search": "cardio"})
        self.assertEqual(response.json()["count"], 1)
        self.assertEqual(response.json()["results"][0]["social_name"], "Dr. Bruno Lima")

    def test_retrieve(self):
        professional = self.create_professional()
        response = self.client.get(f"{URL}{professional.pk}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["id"], professional.pk)

    def test_retrieve_not_found_returns_json_404(self):
        response = self.client.get(f"{URL}9999/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("detail", response.json())

    def test_put_updates_all_fields(self):
        professional = self.create_professional()
        payload = {**VALID_PAYLOAD, "profession": "Psiquiatra"}
        response = self.client.put(f"{URL}{professional.pk}/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        professional.refresh_from_db()
        self.assertEqual(professional.profession, "Psiquiatra")

    def test_patch_updates_partially(self):
        professional = self.create_professional()
        response = self.client.patch(
            f"{URL}{professional.pk}/", {"contact": "(11) 98765-4321"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        professional.refresh_from_db()
        self.assertEqual(professional.contact, "(11) 98765-4321")

    def test_delete_returns_204(self):
        professional = self.create_professional()
        response = self.client.delete(f"{URL}{professional.pk}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Professional.objects.filter(pk=professional.pk).exists())

    def test_delete_with_appointments_returns_409(self):
        professional = self.create_professional()
        Appointment.objects.create(
            date=timezone.now() + timezone.timedelta(days=2), professional=professional
        )
        response = self.client.delete(f"{URL}{professional.pk}/")
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(Professional.objects.filter(pk=professional.pk).exists())

    def test_nested_appointments_endpoint(self):
        professional = self.create_professional()
        other = self.create_professional(social_name="Dr. Outro Nome")
        future = timezone.now() + timezone.timedelta(days=3)
        Appointment.objects.create(date=future, professional=professional)
        Appointment.objects.create(date=future, professional=other)
        response = self.client.get(f"{URL}{professional.pk}/appointments/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["count"], 1)
        self.assertEqual(response.json()["results"][0]["professional"], professional.pk)


class ProfessionalValidationTests(ProfessionalAPITestCase):
    def test_missing_fields_returns_400_with_each_field(self):
        response = self.client.post(URL, {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        for field in ["social_name", "profession", "address", "contact"]:
            self.assertIn(field, response.json())

    def test_invalid_contact_returns_400(self):
        response = self.client.post(URL, {**VALID_PAYLOAD, "contact": "abc"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("contact", response.json())

    def test_phone_contact_is_accepted(self):
        response = self.client.post(
            URL, {**VALID_PAYLOAD, "contact": "+55 (11) 98765-4321"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_too_long_name_returns_400(self):
        response = self.client.post(URL, {**VALID_PAYLOAD, "social_name": "a" * 121}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_name_that_is_only_html_returns_400(self):
        response = self.client.post(
            URL, {**VALID_PAYLOAD, "social_name": "<b></b><i></i>"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_non_string_value_returns_400(self):
        response = self.client.post(URL, {**VALID_PAYLOAD, "profession": {"a": 1}}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_malformed_json_returns_400(self):
        response = self.client.post(URL, "{nao-e-json", content_type="application/json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unsupported_content_type_returns_415(self):
        response = self.client.post(URL, "a=b", content_type="application/x-www-form-urlencoded")
        self.assertEqual(response.status_code, status.HTTP_415_UNSUPPORTED_MEDIA_TYPE)

    def test_html_is_sanitized_before_saving(self):
        payload = {
            **VALID_PAYLOAD,
            "social_name": "<script>alert(1)</script>Dra. <b>Alex</b> Souza",
        }
        response = self.client.post(URL, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.json()["social_name"], "Dra. Alex Souza")

    def test_sql_injection_payload_is_stored_literally_and_tables_survive(self):
        evil = "Robert'); DROP TABLE professionals_professional;--"
        response = self.client.post(URL, {**VALID_PAYLOAD, "social_name": evil}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Professional.objects.get(pk=response.json()["id"]).social_name, evil)
        self.assertEqual(Professional.objects.count(), 1)

    def test_sql_injection_in_search_returns_no_extra_rows(self):
        self.create_professional()
        response = self.client.get(URL, {"search": "' OR 1=1 --"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["count"], 0)


class ProfessionalAuthTests(ProfessionalAPITestCase):
    def test_unauthenticated_requests_return_401(self):
        self.client = APIClient()  # sem credenciais
        professional = self.create_professional()
        calls = [
            self.client.get(URL),
            self.client.post(URL, VALID_PAYLOAD, format="json"),
            self.client.get(f"{URL}{professional.pk}/"),
            self.client.put(f"{URL}{professional.pk}/", VALID_PAYLOAD, format="json"),
            self.client.delete(f"{URL}{professional.pk}/"),
        ]
        for response in calls:
            self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_non_staff_can_read_but_not_write(self):
        professional = self.create_professional()
        self.client.force_authenticate(self.reader)
        self.assertEqual(self.client.get(URL).status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.post(URL, VALID_PAYLOAD, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.patch(
                f"{URL}{professional.pk}/", {"profession": "X"}, format="json"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.delete(f"{URL}{professional.pk}/").status_code, status.HTTP_403_FORBIDDEN
        )
