import datetime

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from stages.models.convention import Convention, _annee_convention, _generer_numero_convention


# --- Tests de génération de numéro ---

@pytest.mark.django_db
def test_premiere_convention_2027_est_conv_2027_001(monkeypatch):
    "La première convention de 2027 est CONV-2027-001."
    monkeypatch.setattr(
        "stages.models.convention._annee_convention",
        lambda: 2027,
    )
    convention = Convention.objects.create()
    assert convention.numero == "CONV-2027-001"


@pytest.mark.django_db
def test_deuxieme_convention_2027_est_conv_2027_002(monkeypatch):
    "La deuxième convention de 2027 est CONV-2027-002."
    monkeypatch.setattr(
        "stages.models.convention._annee_convention",
        lambda: 2027,
    )
    Convention.objects.create()
    convention2 = Convention.objects.create()
    assert convention2.numero == "CONV-2027-002"


@pytest.mark.django_db
def test_premiere_2028_meme_avec_conventions_2027(monkeypatch):
    "Première convention de 2028 est CONV-2028-001 même après 2027."
    monkeypatch.setattr(
        "stages.models.convention._annee_convention",
        lambda: 2027,
    )
    Convention.objects.create()
    Convention.objects.create()
    
    monkeypatch.setattr(
        "stages.models.convention._annee_convention",
        lambda: 2028,
    )
    convention_2028 = Convention.objects.create()
    assert convention_2028.numero == "CONV-2028-001"


@pytest.mark.django_db
def test_enregistrement_ne_change_pas_numero(monkeypatch):
    "Enregistrer ne change pas le numéro existant."
    monkeypatch.setattr(
        "stages.models.convention._annee_convention",
        lambda: 2027,
    )
    convention = Convention.objects.create()
    ancien = convention.numero
    convention.save()
    assert convention.numero == ancien


@pytest.mark.django_db
def test_5_conventions_2027_suppression_3ieme_006(monkeypatch):
    "5 conventions 2027, suppression 3ème, suivante est 006."
    monkeypatch.setattr(
        "stages.models.convention._annee_convention",
        lambda: 2027,
    )
    # 5 conventions
    for _ in range(5):
        Convention.objects.create()
    # La troisième a numero CONV-2027-003
    troisieme = Convention.objects.get(numero="CONV-2027-003")
    troisieme.delete()
    # Nouvelle convention
    nouvelle = Convention.objects.create()
    assert nouvelle.numero == "CONV-2027-006"


@pytest.mark.django_db
def test_contrainte_unicite_numero_deja_present(db):
    "Contrainte DB: deux conventions ne peuvent pas avoir le même numéro."
    Convention.objects.create(numero="CONV-2027-001")
    with pytest.raises(IntegrityError):
        Convention.objects.create(numero="CONV-2027-001")


# --- Tests de validation ---

@pytest.mark.django_db
def test_date_signature_futur_rejetee():
    "Date de signature dans le futur refusée par clean()."
    date_futur = datetime.date.today() + datetime.timedelta(days=1)
    convention = Convention(numero="CONV-2027-001", date_signature=date_futur)
    try:
        convention.full_clean()
        assert False, "Should have raised ValidationError"
    except ValidationError:
        pass


@pytest.mark.django_db
def test_date_signature_nulle_acceptable():
    "Date de signature nulle est acceptable."
    convention = Convention(numero="CONV-2027-001", date_signature=None)
    try:
        convention.full_clean()
    except ValidationError as e:
        assert False, f"full_clean should accept null date, got: {e}"


@pytest.mark.django_db
def test_date_signature_past_acceptable():
    "Date de signature passée est acceptable."
    hier = datetime.date.today() - datetime.timedelta(days=1)
    convention = Convention(numero="CONV-2027-001", date_signature=hier)
    try:
        convention.full_clean()
    except ValidationError as e:
        assert False, f"full_clean should accept past date, got: {e}"
