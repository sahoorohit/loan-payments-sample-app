from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from .constants import (
    PaymentImplementationChoices,
    PaymentModeChoices,
    PaymentStatusChoices,
)
from .models import Loan, PaymentHistory, PaymentRequest, RelatedParty


class BaseTestCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        # regular user
        cls.regular_username: str = "johndoe"
        cls.regular_email: str = "john@example.com"
        cls.regular_password: str = "pass@test"
        cls.regular_user = User.objects.create_user(
            username=cls.regular_username,
            email=cls.regular_email,
            password=cls.regular_password,
        )
        cls.regular_related_party = RelatedParty.objects.create(
            first_name="John",
            last_name="Doe",
            email=cls.regular_email,
            user=cls.regular_user,
        )

        # staff user
        cls.staff_username: str = "jane"
        cls.staff_email: str = "staff@example.com"
        cls.staff_password: str = "pass@test"
        cls.staff_user = User.objects.create_user(
            username=cls.staff_username,
            email=cls.staff_email,
            password=cls.staff_password,
            is_staff=True,
        )
        cls.staff_related_party = RelatedParty.objects.create(
            first_name="Jane",
            last_name="Doe",
            email=cls.staff_email,
            user=cls.staff_user,
        )

    def setUp(self):
        self.client = APIClient()

    def login_as_staff_user(self):
        self.client.login(username=self.staff_username, password=self.regular_password)

    def login_as_regular_user(self):
        self.client.login(
            username=self.regular_username, password=self.regular_password
        )


class RelatedPartyModelTest(BaseTestCase):
    def setUp(self):
        self.url = reverse("relatedparty-list")

    def test_get_related_party_when_logged_in_as_regular_user(self):
        expected: dict = {"status_code": status.HTTP_200_OK, "count": 1}

        self.login_as_regular_user()

        response = self.client.get(self.url, format="json")
        self.assertEqual(response.status_code, expected["status_code"])
        self.assertEqual(response.json().get("count"), expected["count"])

    def test_get_related_party_when_logged_in_as_staff_user(self):
        expected: dict = {"status_code": status.HTTP_200_OK, "count": 2}

        self.login_as_staff_user()

        response = self.client.get(self.url, format="json")
        self.assertEqual(response.status_code, expected["status_code"])
        self.assertEqual(response.json().get("count"), expected["count"])

    def test_create_related_party(self):
        expected: dict = {"status_code": status.HTTP_405_METHOD_NOT_ALLOWED}

        self.login_as_regular_user()

        create_response = self.client.post(self.url, format="json")
        self.assertEqual(create_response.status_code, expected["status_code"])

    def test_delete_related_party(self):
        expected: dict = {"status_code": status.HTTP_405_METHOD_NOT_ALLOWED}

        self.login_as_staff_user()

        response = self.client.get(self.url, format="json")
        related_party_id: str = response.json().get("results", [])[0].get("id")

        delete_url = f"{self.url}{related_party_id}/"
        delete_response = self.client.delete(delete_url, format="json")
        self.assertEqual(delete_response.status_code, expected["status_code"])


"""
class LoanModelTest(TestCase):
    def setUp(self):
        pass

    def test_create_loan_when_logged_in_as_regular_user(self):
        pass

    def test_create_loan_when_logged_in_as_staff_user(self):
        pass

    def test_get_loans_when_logged_in_as_regular_user(self):
        pass

    def test_get_loans_when_logged_in_as_staff_user(self):
        pass

    def test_get_loan_when_logged_in_as_regular_user_and_not_loan_owner(self):
        pass

    def test_get_loan_when_logged_in_as_regular_user_and_loan_owner(self):
        pass

    def test_initiate_payment_request_of_loan(self):
        pass

    def test_get_payment_requests_of_loan(self):
        pass

    def test_payment_request_webhook_of_loan_when_signature_mismatch(self):
        pass

    def test_payment_request_webhook_of_loan_with_missing_details(self):
        pass

    def test_payment_request_webhook_of_loan_when_its_already_completed(self):
        pass

    def test_payment_request_webhook_of_loan_when_its_already_cancelled(self):
        pass

    def test_payment_request_webhook_of_loan_with_status_completed(self):
        pass

    def test_get_payment_history_of_loan(self):
        pass


class PaymentRequestModelTest(TestCase):
    def setUp(self):
        pass

    def test_get_payment_requests_when_logged_in_as_regular_user(self):
        pass

    def test_get_payment_requests_when_logged_in_as_staff_user(self):
        pass

    def test_cancel_payment_requests_when_logged_in_as_regular_user_and_owner(self):
        pass

    def test_cancel_payment_requests_when_logged_in_as_regular_user_and_not_owner(self):
        pass

    def test_create_payment_request(self):
        pass

    def test_delete_payment_request(self):
        pass


class PaymentHistoryModelTest(TestCase):
    def setUp(self):
        pass

    def test_get_payment_history_when_logged_in_as_regular_user(self):
        pass

    def test_get_payment_history_when_logged_in_as_staff_user(self):
        pass

    def test_create_payment_history(self):
        pass

    def test_delete_payment_history(self):
        pass

"""
