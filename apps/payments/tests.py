import hashlib
import hmac
import json
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.business.models import Business
from apps.campaigns.models import Campaign
from apps.collaborations.models import CollaborationRequest
from apps.creators.models import CreatorProfile
from .models import CampaignPayment, WebhookEventLog
from .services import calculate_commission_breakdown

User = get_user_model()


class PaymentsPhase6Tests(TestCase):
    def setUp(self):
        self.biz_user = User.objects.create_user(username='paybiz', email='paybiz@example.com', password='Password123!')
        self.cr_user = User.objects.create_user(username='paycr', email='paycr@example.com', password='Password123!')
        self.business = Business.objects.create(owner=self.biz_user, name='Pay Test Cafe', city='Hyderabad', gst_number='36AAAAA0000A1Z5')
        self.creator = CreatorProfile.objects.create(user=self.cr_user, display_name='Pay Creator', city='Hyderabad')
        self.campaign = Campaign.objects.create(business=self.business, title='Launch Promo', description='Test', budget=Decimal('10000.00'))
        self.collab = CollaborationRequest.objects.create(
            campaign=self.campaign, creator=self.creator, proposed_price=Decimal('10000.00'),
            agreed_price=Decimal('10000.00'), status='accepted',
        )
        self.api = APIClient()

    def test_commission_and_gst_calculation(self):
        b = calculate_commission_breakdown(Decimal('10000.00'))
        self.assertEqual(b['commission_percent'], Decimal('10'))
        self.assertEqual(b['commission_amount'], Decimal('1000.00'))
        self.assertEqual(b['gst_amount'], Decimal('180.00'))
        self.assertEqual(b['creator_net_amount'], Decimal('9000.00'))

    def test_campaign_order_verify_invoice_and_earnings(self):
        self.api.force_authenticate(user=self.biz_user)
        order = self.api.post(reverse('api_campaign_create_order'), {'collaboration_id': self.collab.pk}, format='json')
        self.assertEqual(order.status_code, status.HTTP_201_CREATED)
        self.assertEqual(order.data['commission_amount'], '1000.00')
        self.assertEqual(order.data['creator_net_amount'], '9000.00')

        ver = self.api.post(reverse('api_campaign_verify_payment'), {
            'razorpay_order_id': order.data['razorpay_order_id'],
            'razorpay_payment_id': 'pay_cmp_123',
            'razorpay_signature': 'mock_sig',
        }, format='json')
        self.assertEqual(ver.status_code, status.HTTP_200_OK)
        self.collab.refresh_from_db()
        self.assertEqual(self.collab.status, 'funded')

        # Invoice PDF download
        inv_resp = self.api.get(reverse('api_campaign_invoice_pdf', kwargs={'invoice_number': order.data['invoice_number']}))
        self.assertEqual(inv_resp.status_code, 200)
        self.assertTrue(inv_resp.content.startswith(b'%PDF'))

        # Creator earnings reflects net ₹9000
        self.api.force_authenticate(user=self.cr_user)
        earn = self.api.get(reverse('api_creator_earnings'))
        self.assertEqual(earn.status_code, 200)
        self.assertEqual(earn.data['net_earnings_eligible'], '9000.00')

    @override_settings(RAZORPAY_WEBHOOK_SECRET='whsec_test_secret')
    def test_razorpay_webhook_hmac_verification(self):
        payload = json.dumps({'event': 'payment.captured'}).encode('utf-8')
        good_sig = hmac.new(b'whsec_test_secret', payload, hashlib.sha256).hexdigest()

        bad = self.client.post(reverse('api_razorpay_webhook'), data=payload, content_type='application/json', HTTP_X_RAZORPAY_SIGNATURE='wrong')
        self.assertEqual(bad.status_code, 400)

        ok = self.client.post(reverse('api_razorpay_webhook'), data=payload, content_type='application/json', HTTP_X_RAZORPAY_SIGNATURE=good_sig)
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(WebhookEventLog.objects.filter(signature_valid=True).count(), 1)
