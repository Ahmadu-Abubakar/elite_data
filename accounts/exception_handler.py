
# custom exception_handler 
from rest_framework.views import exception_handler
from rest_framework.exceptions import ValidationError


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is None:
        return response

    if isinstance(exc, ValidationError):
        response.data = {
            "success": False,
            "message": "Validation failed.",
            "errors": response.data,
        }

    return response






# Custom Exception___________
class AuthError(Exception):
    """Base exception for all authentication and authorization issues."""
    pass

class InvalidCredentialsError(AuthError):
    """Raised when the provided username or password is incorrect."""
    pass

class EmailNotVerifiedError(AuthError):
    def __init__(self, message="Please verify your Email first!.", email=None):
        super().__init__(message)
        self.email = email
    pass

class MissingUserError(AuthError):
    """Raised when User is missing from certain record"""
    pass


# Otp exceptions handler
class OtpException(Exception):
    """Raised when otp issue happens!."""
    pass
class MissingKeyError(OtpException):
    """Raised when key is missing!. """
    pass

class EmailDeliveryError(OtpException):
    """Raised when the email delivery fails"""
    pass

class OtpExpiredError(OtpException):
    """Raised when otp timeout """
    pass





