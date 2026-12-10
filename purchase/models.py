from django.db import models
import uuid
from accounts.models import User
from catalog.models import Catalog


class Purchase(models.Model):
    class PurchaseState(models.TextChoices):
        PROCESSING = "PROCESSING", "processing"
        FAILED = "FAILED", "failed"
        SUCCESS = "SUCCESS", "success"


    class PurchaseType(models.TextChoices):
        AIRTIME = "AIRTIME", "airtime"
        DATA_BUNDLE = "DATA_BUNDLE", " data bundle"


    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    user = models.ForeignKey(
        User, 
        on_delete=models.PROTECT
    )

    purchase_state = models.CharField(
        max_length=40,
        choices=PurchaseState.choices,
        default=PurchaseState.PROCESSING
    )

    purchase_type =  models.CharField(
        max_length=40,
        choices=PurchaseType.choices
    )

    catalog = models.ForeignKey(
        Catalog,
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )


    recipient = models.CharField(
        max_length=50
    ) 

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    


# Create your models here.
