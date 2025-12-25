from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .constants import (
    PaymentStatusChoices,
)
from .models import Loan, PaymentHistory, PaymentRequest, RelatedParty
from .permissions import IsStaffForCreate
from .serializers import (
    LoanSerializer,
    PaymentHistorySerializer,
    PaymentRequestSerializer,
    RelatedPartySerializer,
)
from .utils import is_valid_webhook_signature, process_payment_webhook


class RelatedPartyViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing Related Parties.
    Provides CRUD operations for related parties.
    """

    http_method_names = ["get"]
    queryset = RelatedParty.objects.all()
    serializer_class = RelatedPartySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter to show only related parties for the authenticated user"""
        user = self.request.user
        if user.is_staff:
            return RelatedParty.objects.all()
        return RelatedParty.objects.filter(user=user)


class LoanViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing Loans.
    Provides CRUD operations for loans.
    """

    http_method_names = ["get", "post"]
    queryset = Loan.objects.all()
    serializer_class = LoanSerializer
    permission_classes = [permissions.IsAuthenticated, IsStaffForCreate]

    def get_queryset(self):
        """Filter to show only loans for the authenticated user's contacts"""
        user = self.request.user
        if user.is_staff:
            return Loan.objects.all()
        return Loan.objects.filter(contact__user=user)

    @action(detail=True, url_path="payment-requests", methods=["get"])
    def payment_requests(self, request, pk=None):
        """Get all payment requests for this loan"""
        loan = self.get_object()
        payment_requests = loan.payment_requests.all()
        serializer = PaymentRequestSerializer(payment_requests, many=True)
        return Response(serializer.data)

    @action(detail=True, url_path="payment-request", methods=["post"])
    def initiate_payment_request(self, request, pk=None):
        """Process a payment for this loan: create a PaymentRequest and return it"""
        loan = self.get_object()
        # payment_amount and payment_frequency should be provided by client
        # Assume that we make a 3rd party Vendor call here to initiate payment processing request
        serializer = PaymentRequestSerializer(
            data=request.data,
            context={
                "request": request,
                "loan": loan,
            },
        )
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, url_path="payment-history", methods=["get"])
    def payment_history(self, request, pk=None):
        """Get payment history for this loan"""
        loan = self.get_object()
        history = loan.payment_histories.all()
        serializer = PaymentHistorySerializer(history, many=True)
        return Response(serializer.data)

    # Assume that this endpoint is called by the external payment processor webhook
    @action(
        detail=True,
        methods=["post"],
        url_path="payment-webhook",
        authentication_classes=[],
        permission_classes=[],
    )
    def payment_webhook(self, request, pk=None):
        """Webhook endpoint to update payment request status to processed (success)"""
        # Simple token authentication (replace with a more secure method as needed)
        signature = request.headers.get("X-Signature")
        if not is_valid_webhook_signature(
            signature=signature,
            body=request.body,
        ):
            return Response(
                {"detail": "Invalid signature"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        payment_request_id = request.data.get("payment_request_id")
        payment_status = request.data.get("status")

        if not payment_request_id or not payment_status:
            return Response(
                {"detail": "Missing required fields."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            payment_request = process_payment_webhook(
                loan_id=pk,
                payment_request_id=payment_request_id,
                payment_status=payment_status,
            )
        except ValidationError as exc:
            return Response(
                {"detail": exc.detail},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = PaymentRequestSerializer(payment_request)
        return Response(serializer.data, status=status.HTTP_200_OK)


class PaymentRequestViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing Payment Requests.
    Provides CRUD operations for payment requests.
    """

    http_method_names = ["get"]
    queryset = PaymentRequest.objects.all()
    serializer_class = PaymentRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter to show only payment requests created by the authenticated user"""
        user = self.request.user
        if user.is_staff:
            return PaymentRequest.objects.all()
        return PaymentRequest.objects.filter(request_raised_by=user)

    def create(self, request, *args, **kwargs):
        return Response(
            {"detail": "Creating payment requests is not allowed."},
            status=status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def perform_create(self, serializer):
        """Set the request_raised_by to the current user"""
        serializer.save(request_raised_by=self.request.user)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """Cancel a payment request"""
        payment_request = self.get_object()
        if payment_request.status not in [
            PaymentStatusChoices.COMPLETED,
            PaymentStatusChoices.CANCELLED,
        ]:
            # TODO: Assume that we make a 3rd party Vendor call here to cancel payment processing request
            # and based on the status we should modify the status on our side
            payment_request.status = PaymentStatusChoices.CANCELLED
            payment_request.save()
            serializer = self.get_serializer(payment_request)
            return Response(serializer.data)
        return Response(
            {"error": "Cannot cancel a completed or already cancelled request"},
            status=status.HTTP_400_BAD_REQUEST,
        )


class PaymentHistoryViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing Payment History.
    Provides CRUD operations for payment history records.
    """

    http_method_names = ["get"]
    queryset = PaymentHistory.objects.all()
    serializer_class = PaymentHistorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter to show only payment history for the authenticated user's loans"""
        user = self.request.user
        if user.is_staff:
            return PaymentHistory.objects.all()
        return PaymentHistory.objects.filter(loan__contact__user=user)
