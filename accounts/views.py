
from rest_framework.response import Response
from .models import UserOTP
from rest_framework.views import APIView
from .serializers import (
    RegisterSerializer,
    LoginSerializer,
    OtpVerificationSerializer
)

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.throttling import ScopedRateThrottle
from .services import (
    login_user,
)
from .exception_handler import (
    InvalidCredentialsError,
    EmailNotVerifiedError,
    EmailDeliveryError,
    MissingUserError,
    OtpException,
    OtpExpiredError,
    MissingKeyError,

)
from .token_service import (
    generate_email_verification_token,
    refresh_access_token,
    InvalidTokenError
)

from .otp_services import (
    verify_email_verification_otp,
    store_and_deliver_otp,
    get_emailVerificationOTP_metadata
)

import math
import jwt
from django.conf import settings
from django.contrib.auth import get_user_model

from core.throttle import FiveMinuteScopedRateThrottle
import time




class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):

        serializer = RegisterSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        user = serializer.save()
        # OTP code process
        try:
            store_and_deliver_otp(
                user,
                UserOTP.Purpose.EMAIL
            )
        except EmailDeliveryError:
            return Response(
                {
                    "success": False,
                    "code": "EMAIL_DELIVERY_FAILED",
                    "message": (
                        "Your account was created, "
                        "but we couldn't send the verification email. "
                        "Please try again later."
                    )
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED
        ) 



# login view___________
class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]


    def post(self, request):


        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(
            raise_exception=True
        )


        try:
            result = login_user(
                email=serializer.validated_data["email"],
                password=serializer.validated_data["password"]
            )
        
        except InvalidCredentialsError as e:
            return Response ({
                "success" : False,
                "code" : "INVALID_CREDENTIAL",
                "message" : str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        
        except EmailNotVerifiedError as e:
            return Response ({
                "success" : False,
                "code": "EMAIL_NOT_VERIFIED",
                "message" : str(e)
            }, status=status.HTTP_403_FORBIDDEN)
        

        response =  Response (
            {
                "success" : True,
                "access_token" : result["access_token"],
                "user" : result["user"]
            },
            status=status.HTTP_200_OK
        )

        response.set_cookie(
            key="refresh_token",
            value=result["refresh_token"],
            httponly=True,
            secure=False,       # Local HTTP development only
            samesite="Lax",
            max_age=settings.REFRESH_COOKIE_MAX_AGE,
            path="/api/accounts/"
        )

        return response
    


class RefreshTokenView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    def post(self, request):
        token = request.COOKIES.get("refresh_token")

        if not token:
            return Response(
                {
                    "message" : "Refresh token cookies is missing"
                },
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        try:
            token_data = refresh_access_token(token)
        except InvalidTokenError as e:
            return Response({
                "message" : str(e)
            }, status=status.HTTP_401_UNAUTHORIZED)
        
        return Response(
            token_data,
            status=status.HTTP_200_OK
        )


class OtpVerificationView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]


    def post(self, request):
        serializer = OtpVerificationSerializer (
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        user_email = serializer.validated_data["email"]
        submitted_code = serializer.validated_data['code']

        
        try:
            User = get_user_model()
            user = User.objects.get(email=user_email)


            verify_email_verification_otp(user, submitted_code)
            return Response({
                "success" : True,
                "message"  : f"welcome to elite data {user.username}"
            }, status=status.HTTP_200_OK)

        except User.DoesNotExist:
            return Response({
                "success": False,
                "message": "Invalid or expired code"
            }, status=status.HTTP_401_UNAUTHORIZED)

        except MissingKeyError:
            return Response({
                "success": False,
                "message": "Invalid or expired OTP."
            }, status=status.HTTP_400_BAD_REQUEST)

        except  OtpExpiredError as e :
            return Response({
                "success": False,
                "message": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        
        except MissingUserError :
            return Response({
                "success": False,
                "message": "Invalid or expired OTP."
            }, status=status.HTTP_400_BAD_REQUEST)
        except OtpException :
                return Response({
                    "success": False,
                    "message": "Invalid or expired OTP."
                }, status=status.HTTP_400_BAD_REQUEST)



class ResendEmailVerificationOTPView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [FiveMinuteScopedRateThrottle]
    throttle_scope = "otp_resend"

    def post(self, request, email):
        User = get_user_model()

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
          return Response({
            "success": True,
            "message": (
                "If this account requires verification, "
                "a verification email will be sent."
            )
        }, status=status.HTTP_202_ACCEPTED)
        # get resend policy
        latest_otp = UserOTP.objects.filter(
            user=user,
            purpose=UserOTP.Purpose.EMAIL
        ).order_by("-created_at").first()


        if latest_otp is not None:
            resend_cooldown = latest_otp.resend_cooldown
            current_time = time.time()

            if resend_cooldown and current_time < resend_cooldown:
                remaining = math.ceil(resend_cooldown - current_time)

                return Response({
                    "success": False,
                    "code": "RESEND_COOLDOWN",
                    "message": "Please wait before requesting another code.",
                    "retry_after_seconds": remaining
                }, status=status.HTTP_429_TOO_MANY_REQUESTS)

        
        try:
            store_and_deliver_otp(user, UserOTP.Purpose.EMAIL)

            # Retrieve metadata for the newly created OTP
            metadata = get_emailVerificationOTP_metadata(user.email)

            return Response({
                "success": True,
                "message": "A new verification code has been sent.",
                "expired_at": metadata["expired_at"],
                "resend_cooldown": metadata["resend_cooldown"]
            }, status=status.HTTP_200_OK)
       
        except EmailDeliveryError as e:
            return Response ({
                "success" : False,
                "message" : f"{e},  please request another code!."
            }, status=status.HTTP_503_SERVICE_UNAVAILABLE)
            


class OTPPayloadView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]


    def get(self, request, email):

        User = get_user_model()
        try :
           user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({
                "success" : False,
                "message": "Invalid email address!"
            })

        try:
            meta_data = get_emailVerificationOTP_metadata(user.email)
            return Response({
                "success" : True,
                "expired_at" : meta_data["expired_at"],
                "resend_cooldown" : meta_data["resend_cooldown"]
                
            })
        except UserOTP.DoesNotExist as e:
            return Response({
                "success" : False,
                "message" : str(e)
            })

        

# Create your views here.

