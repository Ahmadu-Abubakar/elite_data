import secrets
import string
import hmac
import hashlib

import time

import os
from .models import UserOTP
from notifications.emails import send_email
from django.db import transaction
from .models import User

from .exception_handler import *

from django.core.exceptions import ValidationError

import logging

logger = logging.getLogger(__name__)


def generate_otp():
    otp_digits = string.digits

    otp_code = ''.join(secrets.choice(otp_digits) for _ in range(6))


    return otp_code
        


def digest_otp(user, purpose):

    otp_code = generate_otp()

    # expiry time
    expired_at = int(time.time()) + 120
    resend_cooldown = int(time.time()) + 30


    # hmac message 
    message = f"{user.id}:{otp_code}:{expired_at}:{purpose}".encode("utf-8")


    raw_key = os.getenv('HMAC_SECRET_KEY')

    if not raw_key:
        raise MissingKeyError("missing HMAC key!. ")  

    secret_byte_key = raw_key.encode('utf-8')


    keyed_otp = hmac.digest(secret_byte_key, message, hashlib.sha256)

    result = {
        "user" : user,
        "keyed_otp" : keyed_otp,
        "email" : user.email,
        "otp_code" : otp_code, 
        "expired_at" : expired_at,
        "resend_cooldown" : resend_cooldown
    }

    return result

# Store Otp to postgres and send that otp through email
def store_and_deliver_otp(user, purpose):
    otp_payload = digest_otp(user, purpose)
    
    # old challenge
    older_challenge = UserOTP.objects.filter(
        user=otp_payload["user"],
        purpose=purpose,
        status=UserOTP.Status.ACTIVE
    )
    
    # creating new challenge
    otp_challenge = UserOTP.objects.create(
        user=otp_payload["user"],
        email=otp_payload["email"],
        purpose=purpose,
        otp_hash=otp_payload["keyed_otp"],
        expired_at=otp_payload["expired_at"],
        resend_cooldown=otp_payload["resend_cooldown"]
    )


    try:
        send_email(
            recipient=otp_payload["email"],
            subject="Verify your email address — Elite Data",
            body=f"""
                Hi,

                Welcome to Elite Data!

                Use the verification code below to verify your email address:
                
                {otp_payload["otp_code"]}

                This code expires in 2 minutes. For your security, do not share it with anyone.

                If you didn't request this code, you can safely ignore this email.

                Thank you,

                The Elite Data Team
            """
        )

        # commit the challenges state in one data base transaction 
        with transaction.atomic():

            # terminate the old challenge
            if older_challenge.exists():
                older_challenge.update(status=UserOTP.Status.INVALIDATED)
        
            # Active the new born challenge
            otp_challenge.status=UserOTP.Status.ACTIVE
            otp_challenge.save(update_fields=['status'])


    except EmailDeliveryError as e:

        otp_challenge.status=UserOTP.Status.INVALIDATED
        otp_challenge.save(update_fields=["status"])

        raise EmailDeliveryError(f"email delivery failed: {str(e)}")
    return user




# otp verification process 
def verify_email_verification_otp(user, submitted_code):
    
    purpose = UserOTP.Purpose.EMAIL
    with transaction.atomic():
        # Getting otp record
        try:
            otp_record = UserOTP.objects.select_related('user').select_for_update().get(
                status=UserOTP.Status.ACTIVE,
                    user__id=user.id,
                    purpose=purpose
                )
            
            stored_digest = bytes(otp_record.otp_hash)
        except UserOTP.DoesNotExist:
            logger.warning("User not Found from otp record")
            raise MissingUserError("Invalid or Expired OTP code")
    
        # checking purpose
        if otp_record.purpose != purpose:
            logger.warning("email verification otp's purpose mismatched.")
            raise OtpException("invalid OTP code.")

        
        # Check remaining attempts before processing
        if otp_record.attempts_remaining <= 0:
            otp_record.status = UserOTP.Status.INVALIDATED # lock it down
            otp_record.save(update_fields=['attempts_remaining','status'])
            raise OtpException("No attempts remaining. This OTP is locked.")


        # expiry limit
        current_time = int(time.time())
        expired_time = otp_record.expired_at

        if current_time >= expired_time:
            otp_record.status=UserOTP.Status.INVALIDATED
            otp_record.save(update_fields=['status'])
            raise OtpExpiredError("Timeout!.")


        # decrements on every attempts
        otp_record.attempts_remaining -= 1
        otp_record.save(update_fields=["attempts_remaining"])
            
    
    # HMAC message and secret key setup
    message = f"{otp_record.user_id}:{submitted_code}:{expired_time}:{purpose}".encode("utf-8")
    raw_key = os.getenv("HMAC_SECRET_KEY")

    if not raw_key:
        logger.error("HMAC secret key is missing / wrong key!.")
        raise MissingKeyError("otp service failed please try again later. thank you")

    secret_key = raw_key.encode("utf-8")
    # Generate the expected hash
    expected_digest = hmac.digest(secret_key, message, hashlib.sha256)

     # Otp comparison using constant time check
    if hmac.compare_digest(expected_digest, stored_digest):

        # user state and otp state must succeed or fail together not the other way around
        with transaction.atomic():
            otp_record.status=UserOTP.Status.CONSUMED
            
            if user.email_verified: 
             return user

        
            user.email_verified = True
            user.save(update_fields=["email_verified"])

            otp_record.save(update_fields=['status'])

        return user
    else:
        if otp_record.attempts_remaining <= 0:
            otp_record.status = UserOTP.Status.INVALIDATED
        otp_record.save(update_fields=['attempts_remaining', 'status'])
        raise OtpException("Invalid or Expired OTP code.")


def get_emailVerificationOTP_metadata(email):

    try:
        otp_record = UserOTP.objects.get(
            status=UserOTP.Status.ACTIVE,
            user__email=email,
            purpose=UserOTP.Purpose.EMAIL
        )

        return {
            "expired_at" : otp_record.expired_at,
            "resend_cooldown" : otp_record.resend_cooldown 
        }
    except UserOTP.DoesNotExist:
        raise UserOTP.DoesNotExist("OTP record is missing, please request another code!.")