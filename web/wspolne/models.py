from django.conf import settings
from django.db import models


class Osoba(models.Model):
    """Gość z dostępem: rozszerzenie konta Django. Imię leży w user.first_name,
    a grupa (rodzina / znajomi) w user.groups."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, primary_key=True,
                                related_name="osoba", verbose_name="konto")
    wazne_do = models.DateField("dodatkowe moduły ważne do", null=True, blank=True,
                                help_text="Puste = bezterminowo. Data jest włącznie.")

    class Meta:
        verbose_name = "osoba"
        verbose_name_plural = "osoby"

    def __str__(self):
        return self.user.first_name or self.user.get_username()


class Przydzial(models.Model):
    """Moduł przyznany imiennie. Działa tylko dla modułów z dostep.DO_PRZYZNANIA."""

    osoba = models.ForeignKey(Osoba, on_delete=models.CASCADE, related_name="przydzialy")
    modul = models.CharField("moduł", max_length=40)

    class Meta:
        verbose_name = "przydział"
        verbose_name_plural = "przydziały"
        constraints = [models.UniqueConstraint(fields=["osoba", "modul"], name="przydzial_jeden_na_modul")]

    def __str__(self):
        return f"{self.osoba}: {self.modul}"


class Kategoria(models.Model):
    """Kategoria jednego modułu (np. „Zdrowie” w Kalendarzu)."""

    MODULY = {"kalendarz": "Kalendarz", "magazyn": "Magazyn", "rzeczy_okresowe": "Rzeczy okresowe",
              "finanse": "Finanse"}
    # Klucz = klasa CSS kat--<kolor> (kalendarz.css).
    KOLORY = {"niebieski": "niebieski", "zielony": "zielony", "zolty": "żółty", "czerwony": "czerwony",
              "fioletowy": "fioletowy", "szary": "szary", "pomaranczowy": "pomarańczowy", "turkusowy": "turkusowy"}

    modul = models.CharField("moduł", max_length=40, choices=MODULY)
    nazwa = models.CharField("nazwa", max_length=60)
    kolor = models.CharField("kolor", max_length=20, choices=KOLORY, default="niebieski")

    class Meta:
        verbose_name = "kategoria"
        verbose_name_plural = "kategorie"
        ordering = ["id"]
        constraints = [models.UniqueConstraint(fields=["modul", "nazwa"], name="kategoria_nazwa_w_module")]

    def __str__(self):
        return self.nazwa


class Kontakt(models.Model):
    """Osoba albo firma, do której dzwonisz lub piszesz. Nie ma nic wspólnego z kontami w Dostępach."""

    ROLE = {"serwis": "serwis", "administracja": "administracja", "najemca": "najemca", "rekruter": "rekruter",
            "znajomy": "znajomy", "inne": "inne"}

    imie = models.CharField("imię albo nazwa firmy", max_length=100)
    nazwisko = models.CharField("nazwisko", max_length=100, blank=True)
    rola = models.CharField("rola", max_length=20, choices=ROLE)
    email = models.EmailField("e-mail", blank=True)
    telefon = models.CharField("telefon", max_length=20, blank=True)

    class Meta:
        verbose_name = "kontakt"
        verbose_name_plural = "kontakty"
        ordering = ["imie", "nazwisko", "id"]

    def __str__(self):
        return f"{self.imie} {self.nazwisko}".strip()


class Lokalizacja(models.Model):
    """Miejsce w drzewie dom › pokój › szafa › półka."""

    POZIOMY = {"dom": "dom / mieszkanie", "pokoj": "pokój", "szafa": "szafa / schowek", "polka": "półka"}

    nazwa = models.CharField("nazwa", max_length=100)
    rodzic = models.ForeignKey("self", on_delete=models.PROTECT, null=True, blank=True, related_name="dzieci",
                               verbose_name="wewnątrz")
    poziom = models.CharField("poziom", max_length=10, choices=POZIOMY)
    kod_qr = models.CharField("kod QR", max_length=40, blank=True)

    class Meta:
        verbose_name = "lokalizacja"
        verbose_name_plural = "lokalizacje"
        ordering = ["nazwa", "id"]
        constraints = [
            models.UniqueConstraint(fields=["rodzic", "nazwa"], nulls_distinct=False, name="lokalizacja_nazwa_w_rodzicu"),
            models.UniqueConstraint(fields=["kod_qr"], condition=~models.Q(kod_qr=""), name="lokalizacja_kod_qr"),
            # Dom nie leży w niczym, a wszystko inne leży w czymś.
            models.CheckConstraint(condition=models.Q(poziom="dom", rodzic__isnull=True)
                                   | (~models.Q(poziom="dom") & models.Q(rodzic__isnull=False)),
                                   name="lokalizacja_tylko_dom_bez_rodzica"),
        ]

    def __str__(self):
        return self.nazwa
