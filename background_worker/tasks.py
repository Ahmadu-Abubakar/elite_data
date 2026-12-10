from celery import shared_task

from .coordination import request_synchronization


@shared_task
def synchronize_catalog():
    request_synchronization()

