from django.utils import timezone
from rest_framework import serializers

from .constants import (
    PaymentImplementationChoices,
    PaymentModeChoices,
    PaymentStatusChoices,
)
from .models import Loan, PaymentHistory, PaymentRequest, RelatedParty


class RelatedPartySerializer(serializers.ModelSerializer):
    """Serializer for RelatedParty model"""

    class Meta:
        model = RelatedParty
        fields = ["id", "first_name", "last_name", "email", "phone", "user"]
        read_only_fields = ["id"]


class LoanSerializer(serializers.ModelSerializer):
    """Serializer for Loan model"""

    contact_name = serializers.SerializerMethodField()

    class Meta:
        model = Loan
        fields = [
            "id",
            "loan_number",
            "approved_amount",
            "disbursed_amount",
            "outstanding_amount",
            "loan_payment_amount",
            "payment_due_date",
            "contact",
            "contact_name",
        ]
        read_only_fields = ["id"]

    def get_contact_name(self, obj):
        return f"{obj.contact.first_name} {obj.contact.last_name}"


class PaymentRequestSerializer(serializers.ModelSerializer):
    """Serializer for PaymentRequest model"""

    loan_number = serializers.CharField(source="loan.loan_number", read_only=True)
    raised_by_username = serializers.CharField(
        source="request_raised_by.username", read_only=True
    )

    class Meta:
        model = PaymentRequest
        fields = [
            "id",
            "payment_implementation",
            "payment_mode",
            "payment_amount",
            "status",
            "status_changed_at",
            "payment_frequency",
            "loan",
            "loan_number",
            "payment_date",
            "next_payment_date",
            "created",
            "request_raised_by",
            "raised_by_username",
        ]
        read_only_fields = [
            "id",
            "created",
            "loan",
            "request_raised_by",
            "status",
            "status_changed_at",
            "payment_date",
        ]

    def validate(self, attrs):
        # TODO: validations like
        #   whether to allow the payment if due date has crossed, or add some penalty etc
        #   whether to allow if the amount is more than outstanding amount
        return attrs

    def create(self, validated_data):
        request = self.context["request"]
        loan = self.context["loan"]

        return PaymentRequest.objects.create(
            loan=loan,
            request_raised_by=request.user,
            payment_implementation=validated_data.get(
                "payment_implementation",
                PaymentImplementationChoices.STRIPE,
            ),
            payment_mode=validated_data.get(
                "payment_mode",
                PaymentModeChoices.ACH,
            ),
            status=PaymentStatusChoices.INITIATED,
            payment_amount=validated_data["payment_amount"],
            payment_frequency=validated_data["payment_frequency"],
            payment_date=timezone.now().date(),
        )


class PaymentHistorySerializer(serializers.ModelSerializer):
    """Serializer for PaymentHistory model"""

    loan_number = serializers.CharField(source="loan.loan_number", read_only=True)
    payment_request_id = serializers.UUIDField(
        source="payment_request.id", read_only=True
    )

    class Meta:
        model = PaymentHistory
        fields = [
            "id",
            "payment_amount",
            "processed_at",
            "payment_request",
            "payment_request_id",
            "loan",
            "loan_number",
        ]
        read_only_fields = ["id", "processed_at"]
