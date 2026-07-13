from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.partner.models import Partner
from apps.payment.models import PaymentRequest


class PaymentIdentityTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser('finance-user', 'finance@example.com', 'safe-test-password')
        self.partner = Partner.objects.create(code='PAY-TEST', name='测试收款方')
        self.client.force_authenticate(self.user)

    def test_create_ignores_forged_identity_and_status(self):
        response = self.client.post('/api/payment/requests/', {
            'partner': self.partner.id,
            'payment_type': 'prepay',
            'amount': '800000.00',
            'purpose': '80%预付款',
            'applicant': 'forged-user',
            'approver': 'admin',
            'status': 'paid',
        }, format='json')

        self.assertEqual(response.status_code, 201, response.data)
        payment = PaymentRequest.objects.get(pk=response.data['id'])
        self.assertEqual(payment.applicant, self.user.username)
        self.assertEqual(payment.approver, '')
        self.assertEqual(payment.status, 'draft')
        self.assertTrue(payment.request_no.startswith('PAY-'))

