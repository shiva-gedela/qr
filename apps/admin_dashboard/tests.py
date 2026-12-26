from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from apps.business.models import Business
from apps.campaigns.models import Campaign
from apps.collaborations.models import CollaborationRequest, Dispute
from apps.creators.models import CreatorProfile
from apps.payments.models import CampaignPayment, RefundRecord
from apps.subscriptions.models import AuditLog, Payment, SubscriptionPlan
from apps.subscriptions.services import seed_default_plans

User = get_user_model()


class AdminDashboardPhase7Tests(TestCase):
    def setUp(self):
        seed_default_plans()
        self.admin = User.objects.create_superuser(username='adm', email='adm@example.com', password='Password123!')
        self.user = User.objects.create_user(username='usr', email='usr@example.com', password='Password123!')
        self.creator = CreatorProfile.objects.create(user=self.user, display_name='Pending Creator', city='Hyderabad', verification_status='pending')
        self.biz = Business.objects.create(owner=self.user, name='Pending Cafe', city='Hyderabad', verification_status='pending')
        self.campaign = Campaign.objects.create(business=self.biz, title='Mod Test', description='Test', budget=Decimal('5000.00'))
        self.collab = CollaborationRequest.objects.create(campaign=self.campaign, creator=self.creator, proposed_price=Decimal('5000.00'), agreed_price=Decimal('5000.00'), status='disputed')
        self.dispute = Dispute.objects.create(collaboration=self.collab, raised_by=self.user, reason='Late post')
        plan = SubscriptionPlan.objects.get(code='creator_pro')
        Payment.objects.create(user=self.user, plan=plan, invoice_number='INV-TEST-1', amount=Decimal('399.00'), razorpay_order_id='ord_sub_1', status='captured')
        cp = CampaignPayment.objects.create(
            collaboration=self.collab, payer=self.user, invoice_number='QXCMP-TEST-1',
            gross_amount=Decimal('5000.00'), commission_amount=Decimal('500.00'),
            gateway_fee=Decimal('50.00'), creator_net_amount=Decimal('4500.00'),
            razorpay_order_id='ord_cmp_1', status='captured',
        )
        RefundRecord.objects.create(campaign_payment=cp, amount=Decimal('100.00'), reason='Partial', status='processed')
        self.client = Client()

    def test_staff_only_protection(self):
        self.client.force_login(self.user)
        resp = self.client.get(reverse('marketplace_admin_overview'))
        self.assertEqual(resp.status_code, 302)

    def test_revenue_breakdown_and_moderation_actions(self):
        self.client.force_login(self.admin)
        ov = self.client.get(reverse('marketplace_admin_overview'))
        self.assertEqual(ov.status_code, 200)
        # 399 sub + 500 commission - 50 fee - 100 refund = 749.00
        self.assertContains(ov, '749.00')

        self.client.post(reverse('marketplace_admin_creator_verify', kwargs={'pk': self.creator.pk, 'decision': 'verify'}))
        self.creator.refresh_from_db()
        self.assertEqual(self.creator.verification_status, 'verified')

        self.client.post(reverse('marketplace_admin_business_verify', kwargs={'pk': self.biz.pk, 'decision': 'verify'}))
        self.biz.refresh_from_db()
        self.assertTrue(self.biz.is_verified)

        self.client.post(reverse('marketplace_admin_dispute_resolve', kwargs={'pk': self.dispute.pk}), {'status': 'resolved_release', 'resolution_notes': 'OK'})
        self.dispute.refresh_from_db()
        self.assertEqual(self.dispute.status, 'resolved_release')

        self.assertTrue(AuditLog.objects.filter(action='CREATOR_VERIFY').exists())
        self.assertTrue(AuditLog.objects.filter(action='DISPUTE_RESOLVE').exists())
