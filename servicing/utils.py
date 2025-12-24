import threading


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
