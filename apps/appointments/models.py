from django.db import models

from apps.professionals.models import Professional


class Appointment(models.Model):
    """Consulta vinculada a uma pessoa profissional (chave estrangeira)."""

    date = models.DateTimeField("data da consulta")
    professional = models.ForeignKey(
        Professional,
        on_delete=models.PROTECT,  # não apaga histórico de consultas por acidente
        related_name="appointments",
        verbose_name="pessoa profissional",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["date", "id"]
        verbose_name = "consulta"
        verbose_name_plural = "consultas"
        constraints = [
            models.UniqueConstraint(
                fields=["professional", "date"],
                name="unique_professional_date",
                violation_error_message=(
                    "Esta pessoa profissional já possui consulta neste horário."
                ),
            )
        ]

    def __str__(self) -> str:
        return f"Consulta {self.date:%d/%m/%Y %H:%M} - {self.professional.social_name}"
