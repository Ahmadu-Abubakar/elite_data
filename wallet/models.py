from django.db import models
from accounts.models import User
from decimal import Decimal
import uuid
from purchase.models import Purchase

class Wallet(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="wallet"
    )
    balance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00")
    )

# Virtual account credentials
    account_number = models.CharField(
        max_length=10,
        unique=True,
        null=True,
    )

    account_name = models.CharField(
        max_length=100,
        null=True
    )

    bank_name = models.CharField(
        max_length=100,
        null=True
    )

    provider_reference = models.CharField(
        max_length=100,
        null=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )
    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f"{self.user.email} wallet"
    


class Reserve(models.Model):

    class ReserveState(models.TextChoices):
        HELD = "HELD", "held"
        CAPTURED = "CAPTURED", "captured"
        RELEASED = "RELEASED", "released"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    purchase = models.OneToOneField(
        Purchase,
        on_delete=models.PROTECT,
        related_name="reservation",
        editable=False
    )

    wallet = models.ForeignKey(
        Wallet,
        on_delete=models.PROTECT,
        related_name="reservations"
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    status = models.CharField(
        max_length=20,
        choices=ReserveState.choices,
        default=ReserveState.HELD
    )





# Create your models here.
