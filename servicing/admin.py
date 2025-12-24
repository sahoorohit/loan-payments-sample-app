from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import Loan, PaymentHistory, PaymentRequest, RelatedParty


@admin.register(RelatedParty)
class RelatedPartyAdmin(SimpleHistoryAdmin):
    list_display = ("first_name", "last_name", "email", "phone", "user")
    search_fields = ("first_name", "last_name", "email", "phone")
    list_filter = ("user",)


@admin.register(Loan)
class LoanAdmin(SimpleHistoryAdmin):
    list_display = (
        "loan_number",
        "approved_amount",
        "disbursed_amount",
        "outstanding_amount",
        "loan_payment_amount",
        "payment_due_date",
        "contact",
    )
    search_fields = ("loan_number",)
    list_filter = ("contact",)


@admin.register(PaymentRequest)
class PaymentRequestAdmin(SimpleHistoryAdmin):
    list_display = (
        "id",
        "loan",
        "payment_amount",
        "status",
        "payment_frequency",
        "created",
        "request_raised_by",
    )
    search_fields = ("id", "loan__loan_number")
    list_filter = ("status", "payment_frequency", "loan", "request_raised_by")


@admin.register(PaymentHistory)
class PaymentHistoryAdmin(admin.ModelAdmin):
    list_display = ("id", "loan", "payment_amount", "processed_at", "payment_request")
    search_fields = ("id", "loan__loan_number")
    list_filter = ("loan", "payment_request")
