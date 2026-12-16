from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.appointments.models import Appointment
from apps.professionals.models import Professional

User = get_user_model()
URL = "/api/v1/appointments/"


class AppointmentAPITestCase(APITestCase):
    def setUp(self):
        self.staff = User.objects.create_user("staff", password="S3nha-forte-123", is_staff=True)
        self.reader = User.objects.create_user("reader", password="S3nha-forte-123")
        self.client.force_authenticate(self.staff)
        self.professional = Professional.objects.create(
            social_name="Dra. Alex Souza",
            profession="Psicóloga",
            address="Rua das Flores, 100 - São Paulo/SP",
            contact="alex@example.com",
        )
        self.other = Professional.objects.create(
            social_name="Dr. Bruno Lima",
            profession="Cardiologista",
            address="Av. Paulista, 1000 - São Paulo/SP",
            contact="(11) 98765-4321",
        )
        self.future = timezone.now() + timedelta(days=5)

    def create_appointment(self, professional=None, date=None):
        return Appointment.objects.create(
            professional=professional or self.professional, date=date or self.future
        )

    def payload(self, **overrides):
        data = {"date": self.future.isoformat(), "professional": self.professional.pk}
        data.update(overrides)
        return data


class AppointmentCrudTests(AppointmentAPITestCase):
    def test_create_returns_201(self):
        response = self.client.post(URL, self.payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        body = response.json()
        self.assertEqual(body["professional"], self.professional.pk)
        self.assertEqual(body["professional_name"], "Dra. Alex Souza")

    def test_list_is_paginated(self):
        self.create_appointment()
        self.create_appointment(self.other)
        response = self.client.get(URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["count"], 2)

    def test_retrieve_and_404(self):
        appointment = self.create_appointment()
        self.assertEqual(self.client.get(f"{URL}{appointment.pk}/").status_code, 200)
        self.assertEqual(self.client.get(f"{URL}9999/").status_code, 404)

    def test_put_updates_appointment(self):
        appointment = self.create_appointment()
        new_date = self.future + timedelta(days=1)
        response = self.client.put(
            f"{URL}{appointment.pk}/",
            self.payload(date=new_date.isoformat(), professional=self.other.pk),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        appointment.refresh_from_db()
        self.assertEqual(appointment.professional, self.other)
        self.assertEqual(appointment.date, new_date)

    def test_patch_updates_date(self):
        appointment = self.create_appointment()
        new_date = self.future + timedelta(hours=3)
        response = self.client.patch(
            f"{URL}{appointment.pk}/", {"date": new_date.isoformat()}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_put_keeping_a_past_date_is_allowed(self):
        past = timezone.now() - timedelta(days=10)
        appointment = self.create_appointment(date=past)
        response = self.client.put(
            f"{URL}{appointment.pk}/", self.payload(date=past.isoformat()), format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_delete_returns_204(self):
        appointment = self.create_appointment()
        response = self.client.delete(f"{URL}{appointment.pk}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Appointment.objects.filter(pk=appointment.pk).exists())


class AppointmentSearchByProfessionalTests(AppointmentAPITestCase):
    def test_filter_by_professional_id(self):
        self.create_appointment()
        self.create_appointment(self.professional, self.future + timedelta(days=1))
        self.create_appointment(self.other)
        response = self.client.get(URL, {"professional_id": self.professional.pk})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        body = response.json()
        self.assertEqual(body["count"], 2)
        self.assertTrue(all(a["professional"] == self.professional.pk for a in body["results"]))

    def test_filter_with_no_results(self):
        response = self.client.get(URL, {"professional_id": 9999})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["count"], 0)

    def test_filter_with_non_numeric_id_returns_400(self):
        response = self.client.get(URL, {"professional_id": "1 OR 1=1"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("professional_id", response.json())


class AppointmentValidationTests(AppointmentAPITestCase):
    def test_missing_fields_returns_400(self):
        response = self.client.post(URL, {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("date", response.json())
        self.assertIn("professional", response.json())

    def test_past_date_returns_400(self):
        past = (timezone.now() - timedelta(days=1)).isoformat()
        response = self.client.post(URL, self.payload(date=past), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("date", response.json())

    def test_invalid_date_format_returns_400(self):
        response = self.client.post(URL, self.payload(date="amanhã"), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unknown_professional_returns_400(self):
        response = self.client.post(URL, self.payload(professional=9999), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("professional", response.json())

    def test_professional_with_wrong_type_returns_400(self):
        response = self.client.post(
            URL, self.payload(professional="1; DROP TABLE x"), format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_double_booking_same_professional_and_time_returns_400(self):
        self.create_appointment()
        response = self.client.post(URL, self.payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_same_time_for_different_professionals_is_allowed(self):
        self.create_appointment()
        response = self.client.post(URL, self.payload(professional=self.other.pk), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


class AppointmentAuthTests(AppointmentAPITestCase):
    def test_unauthenticated_returns_401(self):
        appointment = self.create_appointment()
        self.client = APIClient()  # sem credenciais
        calls = [
            self.client.get(URL),
            self.client.post(URL, self.payload(), format="json"),
            self.client.get(f"{URL}{appointment.pk}/"),
            self.client.delete(f"{URL}{appointment.pk}/"),
        ]
        for response in calls:
            self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_non_staff_can_read_but_not_write(self):
        appointment = self.create_appointment()
        self.client.force_authenticate(self.reader)
        self.assertEqual(self.client.get(URL).status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.post(URL, self.payload(), format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.delete(f"{URL}{appointment.pk}/").status_code, status.HTTP_403_FORBIDDEN
        )
