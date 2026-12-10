from django.urls import path
from . views import (
    RegisterView,
    LoginView,
    RefreshTokenView,
    OtpVerificationView,
    ResendEmailVerificationOTPView,
    OTPPayloadView
)


urlpatterns = [
    path('register/', RegisterView.as_view()),
    path(
        "otp-verification/", OtpVerificationView.as_view()
    ),
    path("login/", LoginView.as_view()),
    path("refresh/", RefreshTokenView.as_view()),
    path(
       'resend-otp/<str:email>/', ResendEmailVerificationOTPView.as_view(), name='resend-otp'
    ),
    path(
        "otp-metadata/<str:email>/", OTPPayloadView.as_view(), name="otp payload data "
    )

]
