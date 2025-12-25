import hashlib
import hmac
import threading

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from servicing.constants import PaymentStatusChoices
from servicing.models import PaymentHistory, PaymentRequest


def send_email(to: str, body: str) -> bool:
    # TODO: implement the email service call here
    return True


def send_payment_completed_email(payment_request):
    # prepare body using a template file, using the payment request details
    # sending the email in a different thread in the background
    # here, we could have used celery to do so, but for this using the built in threading
    # basic idea is to offload the email notification job from the main thread
    body = ""
    to = payment_request.request_raised_by.email
    thread = threading.Thread(
        target=send_email,
        args=(
            to,
            body,
        ),
        daemon=True,
    )
    thread.start()


def is_valid_webhook_signature(signature: str, body: bytes) -> bool:
    # TODO: add timestamp validation, idempotency key (store it in db and validate to avoid duplicate processing)
    if not signature:
        return False

    expected_signature = hmac.new(
        settings.PAYMENT_WEBHOOK_AUTH_TOKEN.encode(),
        body,
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(signature, expected_signature)


def process_payment_webhook(
    loan_id: str, payment_request_id: str, payment_status: str
) -> PaymentRequest:
    try:
        payment_request = (
            PaymentRequest.objects.select_related("loan")
            .select_for_update()
            .get(pk=payment_request_id)
        )
        if payment_request.loan.id != loan_id:
            raise ValidationError("Invalid loan id.")
    except PaymentRequest.DoesNotExist:
        raise ValidationError("PaymentRequest not found.")

    if payment_request.status in (
        PaymentStatusChoices.COMPLETED,
        PaymentStatusChoices.CANCELLED,
    ):
        raise ValidationError("PaymentRequest already processed.")

    with transaction.atomic():
        if payment_status == PaymentStatusChoices.COMPLETED:
            payment_request.status = PaymentStatusChoices.COMPLETED

            loan = payment_request.loan
            loan.loan_payment_amount += payment_request.payment_amount
            loan.outstanding_amount = max(
                0, loan.outstanding_amount - payment_request.payment_amount
            )
            loan.save(update_fields=["loan_payment_amount", "outstanding_amount"])

            PaymentHistory.objects.create(
                payment_amount=payment_request.payment_amount,
                payment_request=payment_request,
                loan=payment_request.loan,
            )

            transaction.on_commit(
                lambda: send_payment_completed_email(payment_request.id)
            )
        else:
            payment_request.status = PaymentStatusChoices.PROCESSING

        payment_request.status_changed_at = timezone.now()
        payment_request.save(update_fields=["status", "status_changed_at"])

    return payment_request
