from django.db import models


class PaymentImplementationChoices(models.TextChoices):
    STRIPE = "stripe", "Stripe"


class PaymentModeChoices(models.TextChoices):
    ACH = "ach", "ACH"


class PaymentStatusChoices(models.TextChoices):
    INITIATED = "initiated", "Initiated"
    PROCESSING = "processing", "Processing"
    COMPLETED = "completed", "Completed"
    CANCELLED = "cancelled", "Cancelled"


class PaymentFrequencyChoices(models.TextChoices):
    ONE_TIME = "one_time", "One Time"
    MONTHLY = "monthly", "Monthly"
    WEEKLY = "weekly", "Weekly"
    BI_WEEKLY = "bi-weekly", "Bi-Weekly"
