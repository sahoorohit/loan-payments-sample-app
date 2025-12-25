import hashlib
import hmac
from decimal import Decimal
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from .constants import (
    PaymentFrequencyChoices,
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

        # regular user2
        cls.regular_username2: str = "johndoe2"
        cls.regular_email2: str = "john2@example.com"
        cls.regular_password2: str = "pass@test"
        cls.regular_user2 = User.objects.create_user(
            username=cls.regular_username2,
            email=cls.regular_email2,
            password=cls.regular_password2,
        )
        cls.regular_related_party2 = RelatedParty.objects.create(
            first_name="John2",
            last_name="Doe2",
            email=cls.regular_email2,
            user=cls.regular_user2,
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

    def login_as_regular_user2(self):
        self.client.login(
            username=self.regular_username2, password=self.regular_password2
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
        expected: dict = {"status_code": status.HTTP_200_OK, "count": 3}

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


class LoanModelTest(BaseTestCase):
    def setUp(self):
        self.url = reverse("loan-list")

    def generate_webhook_signature(self, payload: dict) -> str:
        def build_multipart_body(data, boundary="BoUnDaRyStRiNg"):
            lines = []

            for key, value in data.items():
                lines.extend(
                    [
                        f"--{boundary}",
                        f'Content-Disposition: form-data; name="{key}"',
                        "",
                        str(value),
                    ]
                )

            lines.append(f"--{boundary}--")
            lines.append("")

            body = "\r\n".join(lines).encode("utf-8")
            return body

        expected_signature = hmac.new(
            settings.PAYMENT_WEBHOOK_AUTH_TOKEN.encode(),
            build_multipart_body(data=payload),
            hashlib.sha256,
        ).hexdigest()
        return expected_signature

    def test_create_loan_when_logged_in_as_regular_user(self):
        expected: dict = {"status_code": status.HTTP_403_FORBIDDEN}

        self.login_as_regular_user()

        create_response = self.client.post(self.url, format="json")
        self.assertEqual(create_response.status_code, expected["status_code"])

    def test_create_loan_when_logged_in_as_staff_user(self):
        expected: dict = {"status_code": status.HTTP_201_CREATED}

        self.login_as_staff_user()

        data = {
            "loan_number": "LOAN1",
            "approved_amount": Decimal(1000),
            "disbursed_amount": Decimal(900),
            "outstanding_amount": Decimal(900),
            "loan_payment_amount": Decimal(0),
            "contact": self.regular_related_party.id,
        }
        create_response = self.client.post(self.url, data, format="json")
        self.assertEqual(create_response.status_code, expected["status_code"])
        self.loan_id = create_response.json().get("id")
        # TODO: assert fields of response

    def test_get_loans_when_logged_in_as_regular_user(self):
        self.test_create_loan_when_logged_in_as_staff_user()

        expected: dict = {"status_code": status.HTTP_200_OK, "count": 1}

        self.login_as_regular_user()

        response = self.client.get(self.url, format="json")
        self.assertEqual(response.status_code, expected["status_code"])
        self.assertEqual(response.json().get("count"), expected["count"])

    def test_get_loans_when_logged_in_as_staff_user(self):
        self.test_create_loan_when_logged_in_as_staff_user()

        expected: dict = {"status_code": status.HTTP_200_OK, "count": 1}

        self.login_as_regular_user()

        response = self.client.get(self.url, format="json")
        self.assertEqual(response.status_code, expected["status_code"])
        self.assertEqual(response.json().get("count"), expected["count"])

    def test_get_loan_when_logged_in_as_regular_user_and_not_loan_owner(self):
        self.test_create_loan_when_logged_in_as_staff_user()

        expected: dict = {"status_code": status.HTTP_404_NOT_FOUND}

        self.login_as_regular_user2()

        detail_url = f"{self.url}{self.loan_id}/"

        response = self.client.get(detail_url, format="json")
        self.assertEqual(response.status_code, expected["status_code"])

    def test_get_loan_when_logged_in_as_regular_user_and_loan_owner(self):
        self.test_create_loan_when_logged_in_as_staff_user()

        expected: dict = {"status_code": status.HTTP_200_OK, "loan_id": self.loan_id}

        self.login_as_regular_user()

        detail_url = f"{self.url}{self.loan_id}/"

        response = self.client.get(detail_url, format="json")
        self.assertEqual(response.status_code, expected["status_code"])
        self.assertEqual(response.json().get("id"), expected["loan_id"])

    def test_initiate_payment_request_of_loan(self):
        self.test_create_loan_when_logged_in_as_staff_user()

        payment_frequency = PaymentFrequencyChoices.WEEKLY
        payment_amount = Decimal(100)
        expected: dict = {
            "status_code": status.HTTP_201_CREATED,
            "payment_frequency": payment_frequency,
            "payment_amount": payment_amount,
            "loan": self.loan_id,
        }

        self.login_as_regular_user()

        initiate_payment_url = f"{self.url}{self.loan_id}/payment-request/"
        payload = {
            "payment_amount": payment_amount,
            "payment_frequency": payment_frequency,
        }
        response = self.client.post(initiate_payment_url, payload, format="json")
        self.payment_request_id = response.json().get("id")

        self.assertEqual(response.status_code, expected["status_code"])
        self.assertEqual(
            response.json().get("payment_frequency"), expected["payment_frequency"]
        )
        self.assertEqual(response.json().get("loan"), expected["loan"])

    def test_get_payment_requests_of_loan(self):
        self.test_initiate_payment_request_of_loan()

        expected: dict = {
            "status_code": status.HTTP_200_OK,
            "payment_request_count": 1,
            "loan": self.loan_id,
        }

        payment_requests_url = f"{self.url}{self.loan_id}/payment-requests/"
        response = self.client.get(payment_requests_url, format="json")

        self.assertEqual(response.status_code, expected["status_code"])
        self.assertEqual(len(response.json()), expected["payment_request_count"])
        self.assertEqual(response.json()[0].get("loan"), expected["loan"])

    def test_payment_request_webhook_of_loan_when_signature_mismatch(self):
        self.test_initiate_payment_request_of_loan()

        valid_payload = {
            "payment_request_id": self.payment_request_id,
            "status": PaymentStatusChoices.COMPLETED,
        }
        headers: dict = {
            "X-Signature": "random-signature",
        }

        expected: dict = {
            "status_code": status.HTTP_401_UNAUTHORIZED,
            "detail": "Invalid signature",
        }

        payment_webhook_url: str = f"{self.url}{self.loan_id}/payment-webhook/"
        response = self.client.post(
            path=payment_webhook_url, data=valid_payload, headers=headers, format="json"
        )

        self.assertEqual(response.status_code, expected["status_code"])
        self.assertEqual(response.json().get("detail"), expected["detail"])

    def test_payment_request_webhook_of_loan_with_missing_details(self):
        self.test_initiate_payment_request_of_loan()

        invalid_valid_payload = {
            "status": PaymentStatusChoices.COMPLETED,
        }
        headers: dict = {
            "X-Signature": self.generate_webhook_signature(
                payload=invalid_valid_payload
            )
        }

        expected: dict = {
            "status_code": status.HTTP_400_BAD_REQUEST,
            "detail": "Missing required fields.",
        }

        payment_webhook_url: str = f"{self.url}{self.loan_id}/payment-webhook/"
        response = self.client.post(
            path=payment_webhook_url,
            data=invalid_valid_payload,
            headers=headers,
            format="json",
        )

        self.assertEqual(response.status_code, expected["status_code"])
        self.assertEqual(response.json().get("detail"), expected["detail"])

    def test_payment_request_webhook_of_loan_when_its_already_completed(self):
        self.test_initiate_payment_request_of_loan()

        payment_request = PaymentRequest.objects.select_for_update().get(
            pk=self.payment_request_id
        )
        payment_request.status = PaymentStatusChoices.COMPLETED
        payment_request.save(update_fields=["status"])

        valid_payload = {
            "payment_request_id": self.payment_request_id,
            "status": PaymentStatusChoices.COMPLETED,
        }
        headers: dict = {
            "X-Signature": self.generate_webhook_signature(payload=valid_payload)
        }

        expected: dict = {
            "status_code": status.HTTP_400_BAD_REQUEST,
            "detail": ["PaymentRequest already processed."],
        }

        payment_webhook_url: str = f"{self.url}{self.loan_id}/payment-webhook/"
        response = self.client.post(
            path=payment_webhook_url, data=valid_payload, headers=headers, format="json"
        )

        self.assertEqual(response.status_code, expected["status_code"])
        self.assertEqual(response.json().get("detail"), expected["detail"])

    def test_payment_request_webhook_of_loan_when_its_already_cancelled(self):
        self.test_initiate_payment_request_of_loan()

        payment_request = PaymentRequest.objects.select_for_update().get(
            pk=self.payment_request_id
        )
        payment_request.status = PaymentStatusChoices.CANCELLED
        payment_request.save(update_fields=["status"])

        valid_payload = {
            "payment_request_id": self.payment_request_id,
            "status": PaymentStatusChoices.COMPLETED,
        }
        headers: dict = {
            "X-Signature": self.generate_webhook_signature(payload=valid_payload)
        }

        expected: dict = {
            "status_code": status.HTTP_400_BAD_REQUEST,
            "detail": ["PaymentRequest already processed."],
        }

        payment_webhook_url: str = f"{self.url}{self.loan_id}/payment-webhook/"
        response = self.client.post(
            path=payment_webhook_url, data=valid_payload, headers=headers, format="json"
        )

        self.assertEqual(response.status_code, expected["status_code"])
        self.assertEqual(response.json().get("detail"), expected["detail"])

    # TODO: patch transaction and mock failure scenarios
    @patch("servicing.utils.send_payment_completed_email")
    def test_payment_request_webhook_of_loan(self, mock_send_email):
        self.test_initiate_payment_request_of_loan()

        valid_payload = {
            "payment_request_id": self.payment_request_id,
            "status": PaymentStatusChoices.COMPLETED,
        }
        headers: dict = {
            "X-Signature": self.generate_webhook_signature(payload=valid_payload)
        }

        expected: dict = {
            "status_code": status.HTTP_200_OK,
        }

        payment_webhook_url: str = f"{self.url}{self.loan_id}/payment-webhook/"

        with transaction.atomic():
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(
                    path=payment_webhook_url,
                    data=valid_payload,
                    headers=headers,
                    format="json",
                )

        self.assertEqual(response.status_code, expected["status_code"])

        payment_request = (
            PaymentRequest.objects.select_related("loan")
            .select_for_update()
            .get(pk=self.payment_request_id)
        )
        loan = payment_request.loan

        self.assertEqual(payment_request.status, PaymentStatusChoices.COMPLETED)
        self.assertEqual(loan.loan_payment_amount, Decimal(100))
        self.assertEqual(loan.outstanding_amount, Decimal(800))

        mock_send_email.assert_called_once_with(payment_request)

    def test_get_payment_history_of_loan(self):
        self.test_payment_request_webhook_of_loan()

        expected: dict = {"status_code": status.HTTP_200_OK, "history_count": 1}

        payment_history_url: str = f"{self.url}{self.loan_id}/payment-history/"
        response = self.client.get(path=payment_history_url, format="json")

        self.assertEqual(response.status_code, expected["status_code"])
        self.assertEqual(len(response.json()), expected["history_count"])


# TODO: implement these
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
