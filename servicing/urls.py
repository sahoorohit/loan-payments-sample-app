from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    LoanViewSet,
    PaymentHistoryViewSet,
    PaymentRequestViewSet,
    RelatedPartyViewSet,
)

router = DefaultRouter()
router.register(r"related-parties", RelatedPartyViewSet, basename="relatedparty")
router.register(r"loans", LoanViewSet, basename="loan")
router.register(r"payment-requests", PaymentRequestViewSet, basename="paymentrequest")
router.register(r"payment-history", PaymentHistoryViewSet, basename="paymenthistory")

urlpatterns = [
    path("", include(router.urls)),
]
