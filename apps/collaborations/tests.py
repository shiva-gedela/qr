from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.business.models import Business
from apps.campaigns.models import Campaign
from apps.creators.models import CreatorProfile
from apps.messaging.models import Message
from apps.reviews.models import Review
from apps.subscriptions.services import seed_default_plans
from .models import CollaborationRequest, Dispute

User = get_user_model()


class CampaignCollaborationPhase5Tests(TestCase):
    def setUp(self):
        seed_default_plans()
        self.biz_user = User.objects.create_user(username='biz', email='biz@example.com', password='Password123!')
        self.creator_user = User.objects.create_user(username='cr', email='cr@example.com', password='Password123!')
        self.outsider = User.objects.create_user(username='out', email='out@example.com', password='Password123!')

        self.business = Business.objects.create(owner=self.biz_user, name='Charminar Roasters', category='food', city='Hyderabad')
        self.creator = CreatorProfile.objects.create(user=self.creator_user, display_name='Hyd Reel Maker', city='Hyderabad')
        self.api = APIClient()
        self.web = Client()

    def test_full_campaign_collaboration_review_messaging_flow(self):
        # 1. Business creates campaign
        self.api.force_authenticate(user=self.biz_user)
        c_resp = self.api.post(reverse('api_campaigns_list_create'), {
            'business': self.business.pk,
            'title': 'Cold Brew Launch Hyderabad',
            'description': 'Showcase our new Jubilee Hills outlet.',
            'target_location': 'Hyderabad',
            'platform': 'instagram',
            'content_type': 'instagram_reel',
            'budget': '6000.00',
            'creators_required': 1,
        }, format='json')
        self.assertEqual(c_resp.status_code, status.HTTP_201_CREATED)
        campaign_id = c_resp.data['id']

        # Quota check: unsubscribed business limited to 1 active campaign
        c_over = self.api.post(reverse('api_campaigns_list_create'), {
            'business': self.business.pk,
            'title': 'Second Campaign Over Quota',
            'description': 'Should be blocked.',
            'budget': '3000.00',
        }, format='json')
        self.assertEqual(c_over.status_code, status.HTTP_400_BAD_REQUEST)

        # 2. Business invites creator
        inv = self.api.post(reverse('api_collaborations_list_create'), {
            'campaign': campaign_id,
            'creator': self.creator.pk,
            'proposed_price': '5000.00',
            'message': 'Would love a Reel!',
        }, format='json')
        self.assertEqual(inv.status_code, status.HTTP_201_CREATED)
        collab_id = inv.data['id']

        # 3. Outsider cannot read messages or perform actions
        self.api.force_authenticate(user=self.outsider)
        self.assertEqual(self.api.get(reverse('api_messaging_thread', kwargs={'collab_id': collab_id})).status_code, 404)

        # 4. Creator negotiates then business/creator agrees and creator accepts
        self.api.force_authenticate(user=self.creator_user)
        neg = self.api.post(reverse('api_collaboration_action', kwargs={'pk': collab_id, 'action': 'negotiate'}), {
            'proposed_price': '5500.00',
            'message': 'Including 2 Stories too.',
        }, format='json')
        self.assertEqual(neg.status_code, status.HTTP_200_OK)
        self.assertEqual(neg.data['status'], 'negotiating')

        # Business cannot self-accept a business-initiated invite
        self.api.force_authenticate(user=self.biz_user)
        bad_acc = self.api.post(reverse('api_collaboration_action', kwargs={'pk': collab_id, 'action': 'accept'}))
        self.assertEqual(bad_acc.status_code, status.HTTP_403_FORBIDDEN)

        self.api.force_authenticate(user=self.creator_user)
        acc = self.api.post(reverse('api_collaboration_action', kwargs={'pk': collab_id, 'action': 'accept'}))
        self.assertEqual(acc.status_code, status.HTTP_200_OK)
        self.assertEqual(acc.data['agreed_price'], '5500.00')

        # 5. Messaging between participants
        m1 = self.api.post(reverse('api_messaging_thread', kwargs={'collab_id': collab_id}), {'body': 'Shooting tomorrow!'}, format='json')
        self.assertEqual(m1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Message.objects.count(), 1)

        # 6. Creator submits deliverable proof
        sub = self.api.post(reverse('api_collaboration_submit', kwargs={'pk': collab_id}), {
            'content_url': 'https://instagram.com/reel/demo123',
            'disclosure_included': True,
        }, format='json')
        self.assertEqual(sub.status_code, status.HTTP_201_CREATED)

        # 7. Business approves deliverable
        self.api.force_authenticate(user=self.biz_user)
        rev_ok = self.api.post(reverse('api_collaboration_review', kwargs={'pk': collab_id}), {
            'decision': 'approve',
            'feedback': 'Awesome Reel!',
        }, format='json')
        self.assertEqual(rev_ok.status_code, status.HTTP_200_OK)
        self.assertEqual(rev_ok.data['status'], 'approved')
        self.creator.refresh_from_db()
        self.assertEqual(self.creator.completed_campaigns_count, 1)

        # 8. Business posts verified review -> updates creator rating_avg
        r = self.api.post(reverse('api_reviews_list_create'), {
            'collaboration': collab_id,
            'rating': 5,
            'comment': 'Great quality and timely delivery!',
        }, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.creator.refresh_from_db()
        self.assertEqual(self.creator.rating_avg, Decimal('5.00'))
        self.assertEqual(self.creator.review_count, 1)
        self.assertEqual(Review.objects.count(), 1)

        # 9. Public campaign web page renders
        web_resp = self.web.get(reverse('campaign_marketplace'))
        self.assertEqual(web_resp.status_code, 200)
        self.assertContains(web_resp, 'Cold Brew Launch Hyderabad')

    def test_dispute_escalation(self):
        campaign = Campaign.objects.create(business=self.business, title='Dispute Test', description='Test', budget=Decimal('2000.00'))
        collab = CollaborationRequest.objects.create(campaign=campaign, creator=self.creator, proposed_price=Decimal('2000.00'), status='submitted')
        self.api.force_authenticate(user=self.biz_user)
        d = self.api.post(reverse('api_collaboration_dispute', kwargs={'pk': collab.pk}), {'reason': 'Missing brand tag'}, format='json')
        self.assertEqual(d.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Dispute.objects.count(), 1)
        collab.refresh_from_db()
        self.assertEqual(collab.status, 'disputed')
