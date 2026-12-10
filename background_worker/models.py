from django.db import models
import uuid
from django.db.models import Q

class Synchronization(models.Model):
    class Status(models.TextChoices):
        FAILED = "FAILED", "failed"
        RUNNING = "RUNNING", "running"
        SUCCEEDED = "SUCCEEDED", "Succeeded"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.RUNNING
    )

    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

class CoordinationState(models.Model):
    id = models.PositiveSmallIntegerField(
        primary_key=True,
        default=1,
        editable=False,
    )
    pending_requested_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(id=1),
                name="coordination_state_singleton",
            )
        ]

# Create your models here.
