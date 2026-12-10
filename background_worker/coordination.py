from django.db import connection
from django.utils import timezone
from .models import CoordinationState
from .synchronization import SynchronizationRun

from catalog.providers.pairgate.prepare_catalog import prepare_catalog
from catalog.providers.pairgate.discover_products import discover_available_products

from django.db import transaction


LOCK_KEY = 123456


def acquire_lock():
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT pg_try_advisory_lock(%s)",
            [LOCK_KEY]
        )
        return cursor.fetchone()[0]


def release_lock():
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT pg_advisory_unlock(%s)",
            [LOCK_KEY]
        )
        return cursor.fetchone()[0]

def record_pending_trigger():
    requested_at = timezone.now()

    with transaction.atomic():
        pending_request = (
            CoordinationState.objects
            .select_for_update()
            .get(pk=1)
        )

        pending_request.pending_requested_at = requested_at

        pending_request.save(
            update_fields=["pending_requested_at"]
        )

    return requested_at

def consume_own_trigger(requested_at):
    with transaction.atomic():
        CoordinationState.objects.filter(
            pk=1,
            pending_requested_at=requested_at
        ).update(
            pending_requested_at=None
        )


def finish_or_continue():
    with transaction.atomic():
        pending_request = (
            CoordinationState.objects
            .select_for_update()
            .get(pk=1)
        )

        if pending_request.pending_requested_at is not None:
            pending_request.pending_requested_at = None
            pending_request.save(
                update_fields=["pending_requested_at"]
            )
            return True

        release_lock()
        return False

def request_synchronization():
    requested_at = record_pending_trigger()

    lock_acquired = acquire_lock()

    if not lock_acquired:
        return


    lock_owned = True

    try:
        consume_own_trigger(requested_at)   
        while True:
            discoveries = discover_available_products()
            incoming_data = prepare_catalog(discoveries)

            sync = SynchronizationRun()
            sync.apply_changes(incoming_data)

            should_continue = finish_or_continue()

            if not should_continue:
                lock_owned = False
                break

    finally:
        if lock_owned:
            release_lock()