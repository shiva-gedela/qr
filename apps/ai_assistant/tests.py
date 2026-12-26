from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.creators.models import CreatorProfile, CreatorRateCard
from apps.notifications.models import DevicePushToken, Notification
from apps.social_accounts.models import SocialAccount

User = get_user_model()


class Phase9IntelligenceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='p9u', email='p9@example.com', password='Password123!')
        self.creator = CreatorProfile.objects.create(user=self.user, display_name='Hyd AI Creator', city='Hyderabad', verification_status='verified')
        CreatorRateCard.objects.create(creator=self.creator, service_type='instagram_reel', price=Decimal('3000.00'))
        SocialAccount.objects.create(creator=self.creator, platform='instagram', handle='@hydai', profile_url='https://instagram.com/hydai', followers_count=60000, engagement_rate=Decimal('0.30'), metric_source='manual_entry')
        self.api = APIClient()

    def test_ai_matching_brief_budget_and_risk_disclaimers(self):
        m = self.api.post(reverse('api_ai_match_creators'), {'city': 'Hyderabad', 'max_budget': 5000}, format='json')
        self.assertEqual(m.status_code, status.HTTP_200_OK)
        self.assertEqual(m.data['recommendations'][0]['display_name'], 'Hyd AI Creator')

        b = self.api.post(reverse('api_ai_budget_suggest'), {'platform': 'instagram', 'followers': 30000}, format='json')
        self.assertEqual(b.status_code, status.HTTP_200_OK)
        self.assertIn('recommended_target_inr', b.data)

        self.api.force_authenticate(user=self.user)
        br = self.api.post(reverse('api_ai_campaign_brief'), {'business_name': 'Jubilee Cafe'}, format='json')
        self.assertEqual(br.status_code, status.HTTP_200_OK)
        self.assertTrue(len(br.data['deliverables']) >= 1)

        risk = self.api.get(reverse('api_ai_engagement_risk', kwargs={'creator_id': self.creator.pk}))
        self.assertEqual(risk.status_code, status.HTTP_200_OK)
        self.assertEqual(risk.data['confidence_level'], 'low')
        self.assertIn('CANNOT definitively identify fake followers', risk.data['limitations'])

    def test_notifications_push_tokens_and_analytics(self):
        n = Notification.objects.create(user=self.user, title='New Invite', body='You got a collaboration invite.')
        self.api.force_authenticate(user=self.user)
        lst = self.api.get(reverse('api_notifications_list'))
        self.assertEqual(lst.status_code, 200)

        rd = self.api.post(reverse('api_notification_read', kwargs={'pk': n.pk}))
        self.assertEqual(rd.status_code, 200)
        n.refresh_from_db()
        self.assertTrue(n.is_read)

        pt = self.api.post(reverse('api_push_token_register'), {'token': 'fcm_tok_123', 'platform': 'android'}, format='json')
        self.assertEqual(pt.status_code, 200)
        self.assertEqual(DevicePushToken.objects.count(), 1)

        an = self.api.get(reverse('api_analytics_me'))
        self.assertEqual(an.status_code, 200)
        self.assertTrue(an.data['creator']['has_profile'])
