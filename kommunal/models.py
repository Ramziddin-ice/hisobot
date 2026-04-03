from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
from .formatters import format_money


MONTH_CHOICES = [
    (1, 'Yanvar'), (2, 'Fevral'), (3, 'Mart'), (4, 'Aprel'),
    (5, 'May'), (6, 'Iyun'), (7, 'Iyul'), (8, 'Avgust'),
    (9, 'Sentyabr'), (10, 'Oktyabr'), (11, 'Noyabr'), (12, 'Dekabr'),
]


class Ijarador(models.Model):
    nomi = models.CharField(max_length=100)
    qavat = models.CharField(max_length=50, blank=True)
    izoh = models.TextField(blank=True)
    faol = models.BooleanField(default=True)
    tartib = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['tartib', 'nomi']

    def __str__(self):
        return f"{self.nomi} ({self.qavat})" if self.qavat else self.nomi


class Hisoblagich(models.Model):
    TURI_CHOICES = [
        ('suv_issiq', 'Issiq suv'),
        ('suv_sovuq', 'Sovuq suv'),
        ('gaz', 'Gaz'),
        ('elektr', 'Elektr energiya'),
    ]

    raqam = models.CharField(max_length=50, unique=True)
    turi = models.CharField(max_length=20, choices=TURI_CHOICES)
    ijarador = models.ForeignKey(Ijarador, on_delete=models.CASCADE, related_name='hisoblagichlar')
    joylashuv = models.CharField(max_length=100, blank=True)
    koeffitsient = models.DecimalField(max_digits=6, decimal_places=2, default=1)
    faol = models.BooleanField(default=True)

    class Meta:
        ordering = ['turi', 'ijarador__nomi']

    def __str__(self):
        return f"{self.get_turi_display()} - {self.raqam} ({self.ijarador.nomi})"


class OylikKorsatkich(models.Model):
    hisoblagich = models.ForeignKey(Hisoblagich, on_delete=models.CASCADE, related_name='korsatkichlar')
    yil = models.PositiveIntegerField()
    oy = models.PositiveIntegerField(choices=MONTH_CHOICES)
    oldingi = models.DecimalField(max_digits=12, decimal_places=3)
    joriy = models.DecimalField(max_digits=12, decimal_places=3)

    class Meta:
        unique_together = ['hisoblagich', 'yil', 'oy']
        ordering = ['-yil', '-oy']

    def __str__(self):
        return f"{self.hisoblagich} — {self.get_oy_display()} {self.yil}"

    @property
    def farq(self):
        return self.joriy - self.oldingi

    @property
    def sarfi(self):
        return self.farq * self.hisoblagich.koeffitsient

    # 👇 SAFE formatlar
    @property
    def farq_display(self):
        return format_money(self.farq, 3)

    @property
    def sarfi_display(self):
        return format_money(self.sarfi, 3)


class Narx(models.Model):
    RESURS_CHOICES = [
        ('suv_issiq', 'Issiq suv'),
        ('suv_sovuq', 'Sovuq suv'),
        ('gaz', 'Gaz'),
        ('elektr', 'Elektr'),
    ]

    resurs = models.CharField(max_length=20, choices=RESURS_CHOICES)
    yil = models.PositiveIntegerField()
    oy = models.PositiveIntegerField(choices=MONTH_CHOICES)
    narx = models.DecimalField(max_digits=12, decimal_places=2,
                               validators=[MinValueValidator(0)])

    class Meta:
        unique_together = ['resurs', 'yil', 'oy']
        ordering = ['-yil', '-oy']

    def __str__(self):
        # ✅ Safe fix
        return (
            f"{self.get_resurs_display()} — "
            f"{self.get_oy_display()} {self.yil}: "
            f"{format_money(self.narx)} so'm"
        )

    @property
    def narx_display(self):
        return f"{format_money(self.narx)} so'm"


class IsitishMavsumi(models.Model):
    yil = models.PositiveIntegerField()
    oy = models.PositiveIntegerField(choices=MONTH_CHOICES)
    isitish_foiz = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    issiq_suv_foiz = models.DecimalField(max_digits=5, decimal_places=2, default=100)

    class Meta:
        unique_together = ['yil', 'oy']
        ordering = ['-yil', '-oy']

    def __str__(self):
        return (
            f"{self.get_oy_display()} {self.yil}: "
            f"Isitish {format_money(self.isitish_foiz, 2)}% / "
            f"Issiq suv {format_money(self.issiq_suv_foiz, 2)}%"
        )


class IjarodorUlushi(models.Model):
    ijarador = models.ForeignKey(Ijarador, on_delete=models.CASCADE, related_name='ulushlar')
    isitish_foiz = models.DecimalField(max_digits=6, decimal_places=3, default=0)
    izoh = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f"{self.ijarador.nomi}: {format_money(self.isitish_foiz, 3)}%"