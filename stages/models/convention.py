import datetime

from django.core.exceptions import ValidationError
from django.db import models


def _annee_convention():
    """Année utilisée pour le numéro de convention.
    Peut être remplacée en test par exemple via:
    from stages.models import _annee_convention
    _annee_convention = lambda: 2027
    """
    return datetime.date.today().year


def _generer_numero_convention():
    """Génère un numéro CONV-YYYY-XXX incrémental pour la année courante."""
    annee = _annee_convention()
    dernier = Convention.objects.filter(
        numero__startswith=f"CONV-{annee}-"
    ).order_by("numero").last()
    if dernier:
        try:
            dernier_numero = int(dernier.numero.split("-")[-1])
            nouveau_numero = dernier_numero + 1
        except (ValueError, IndexError):
            nouveau_numero = 1
    else:
        nouveau_numero = 1
    return f"CONV-{annee}-{nouveau_numero:03d}"


class Convention(models.Model):
    """Convention de stage liee à un stage."""

    classe = models.ForeignKey(
        "Stage",
        on_delete=models.PROTECT,
        related_name="conventions",
        verbose_name="stage concerné",
        null=True,
        blank=True,
    )
    numero = models.CharField(
        "numéro de convention",
        max_length=20,
        unique=True,
        editable=False,
    )
    date_signature = models.DateField(
        "date de signature",
        null=True,
        blank=True,
        help_text="Laisser vide tant que la convention n'est pas signée.",
    )

    class Meta:
        ordering = ["numero"]
        constraints = [
            models.UniqueConstraint(
                fields=["numero"],
                name="unique_numero_convention",
            )
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def save(self, *args, **kwargs):
        """Attribution automatique du numéro à la première enregistrement.
        - Au premier enregistrement : numéro auto-généré.
        - Enregistrement ultérieur : le numéro ne change pas.
        """
        # Si c'est une mise à jour d'un objet existant qui a déjà un numéro,
        # on ne le change pas.
        if self.pk is not None:
            try:
                existing = Convention.objects.get(pk=self.pk)
                if existing.numero:
                    # Conservation du numéro existant
                    self.numero = existing.numero
            except Convention.DoesNotExist:
                pass

        if not self.numero:
            self.numero = _generer_numero_convention()

        super().save(*args, **kwargs)

    def clean(self):
        """Validation au niveau métier."""
        if self.date_signature and self.date_signature > datetime.date.today():
            raise ValidationError(
                {"date_signature": "La date de signature ne peut pas être dans le futur."}
            )

    def __str__(self):
        if self.classe:
            return f"{self.numero} — {self.classe.sujet}"
        return self.numero

    def marquer_signe(self, date_signature=None):
        """Marquer la convention comme signée avec une date."""
        if date_signature is None:
            date_signature = datetime.date.today()
        self.date_signature = date_signature
        self.save(update_fields=["date_signature"])
