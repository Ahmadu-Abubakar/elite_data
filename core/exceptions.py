import math

from rest_framework.views import exception_handler
from rest_framework.exceptions import Throttled


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is None:
        return None

    if isinstance(exc, Throttled):
        wait = exc.wait

        retry_after = (
            math.ceil(wait)
            if wait is not None
            else None
        )

        response.data = {
            "success": False,
            "code": "RATE_LIMITED",
            "message": "Too many requests. Please try again later.",
            "retry_after_seconds": retry_after
        }

    return response