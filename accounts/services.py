from django.conf import settings
from .models import User, UserOTP
import logging
from . token_service import generate_access_token, generate_refresh_token
from .exception_handler import *

from .otp_services import store_and_deliver_otp

logger = logging.getLogger(__name__)
    


# authenticate user___________


def authenticate_user(email, password):
    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        raise InvalidCredentialsError(
            "Invalid email or password"
        )

    if not user.check_password(password):
        raise InvalidCredentialsError(
            "Invalid email or password"
        )

    if not user.is_active:
        raise InvalidCredentialsError(
            "Invalid email or password"
        )

    return user



# logging-in user____________

def login_user(email, password):
    user = authenticate_user(email, password)

    if not user.email_verified:
        # Request verification OTP here.
        purpose = UserOTP.Purpose.EMAIL
        try:
            store_and_deliver_otp(user, purpose)
        except EmailDeliveryError as e:
            raise EmailDeliveryError(str(e))
        raise EmailNotVerifiedError(email=email)

    access_token = generate_access_token(user)
    refresh_token = generate_refresh_token(user)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "user": {
            "user_id": user.id,
            "email": user.email,
            "username": user.username
        }
    }


