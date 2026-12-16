from django.db import models


class Professional(models.Model):
    """Pessoa profissional da saúde."""

    social_name = models.CharField("nome social", max_length=120)
    profession = models.CharField("profissão", max_length=80)
    address = models.CharField("endereço", max_length=255)
    contact = models.CharField("contato", max_length=120)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["social_name", "id"]
        verbose_name = "pessoa profissional"
        verbose_name_plural = "pessoas profissionais"

    def __str__(self) -> str:
        return f"{self.social_name} ({self.profession})"
