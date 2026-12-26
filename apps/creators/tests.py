from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.social_accounts.models import SocialAccount
from apps.subscriptions.services import seed_default_plans
from .models import CreatorCategory, CreatorProfile, CreatorRateCard, CreatorPortfolioItem
from .services import seed_creator_categories

User = get_user_model()


class CreatorPhase2Tests(TestCase):
    def setUp(self):
        seed_default_plans()
        seed_creator_categories()
        self.user = User.objects.create_user(
            username='creator1',
            email='creator1@example.com',
            password='Password123!',
            first_name='Sneha',
            last_name='Reddy',
            city='Hyderabad',
        )
        self.other_user = User.objects.create_user(
            username='other1',
            email='other1@example.com',
            password='Password123!',
        )
        self.api = APIClient()
        self.web = Client()

    def test_categories_seeded_and_public_api(self):
        self.assertEqual(CreatorCategory.objects.count(), 10)
        resp = self.api.get(reverse('api_creator_categories'))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 10)

    def test_create_creator_profile_and_enable_role(self):
        self.api.force_authenticate(user=self.user)
        food = CreatorCategory.objects.get(name='Food')
        resp = self.api.post(reverse('api_creator_me'), {
            'display_name': 'Sneha Hyderabad Eats',
            'tagline': 'Best cafes & biryani spots in Hyderabad',
            'city': 'Hyderabad',
            'state': 'Telangana',
            'languages': ['Telugu', 'English'],
            'category_ids': [food.id],
            'allow_public_indexing': True,
        }, format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data['verification_status'], 'unverified')
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_creator)

    def test_social_account_prevents_spoofed_verification_and_cross_user_delete(self):
        profile = CreatorProfile.objects.create(user=self.user, display_name='Sneha Eats', city='Hyderabad')
        self.api.force_authenticate(user=self.user)
        resp = self.api.post(reverse('api_social_accounts_list_create'), {
            'platform': 'instagram',
            'handle': '@snehaeats',
            'profile_url': 'https://instagram.com/snehaeats',
            'followers_count': 25000,
            'metric_source': 'official_api_verified',  # Attempted spoof
            'verification_status': 'verified',          # Attempted spoof
        }, format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data['metric_source'], 'manual_entry')
        self.assertEqual(resp.data['verification_status'], 'unverified')
        acc_id = resp.data['id']

        # Other user cannot delete Sneha's social account
        self.api.force_authenticate(user=self.other_user)
        del_resp = self.api.delete(reverse('api_social_accounts_detail', kwargs={'pk': acc_id}))
        self.assertEqual(del_resp.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(SocialAccount.objects.filter(pk=acc_id).exists())

    def test_rate_card_and_portfolio_quota_enforcement(self):
        profile = CreatorProfile.objects.create(user=self.user, display_name='Sneha Tech', city='Hyderabad')
        self.api.force_authenticate(user=self.user)

        rc = self.api.post(reverse('api_creator_rate_cards'), {
            'service_type': 'instagram_reel',
            'price': '3500.00',
            'turnaround_days': 2,
        }, format='json')
        self.assertEqual(rc.status_code, status.HTTP_201_CREATED)
        self.assertEqual(CreatorRateCard.objects.filter(creator=profile).count(), 1)

        # Unsubscribed creator limit is 3 portfolio items
        for i in range(3):
            ok = self.api.post(reverse('api_creator_portfolio'), {
                'title': f'Promo {i+1}',
                'platform': 'instagram',
            }, format='json')
            self.assertEqual(ok.status_code, status.HTTP_201_CREATED)
        over = self.api.post(reverse('api_creator_portfolio'), {
            'title': 'Promo 4',
            'platform': 'instagram',
        }, format='json')
        self.assertEqual(over.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(CreatorPortfolioItem.objects.filter(creator=profile).count(), 3)

    def test_creator_web_dashboard_and_seo_consent(self):
        profile = CreatorProfile.objects.create(
            user=self.user,
            display_name='Sneha OptOut',
            city='Hyderabad',
            allow_public_indexing=False,
        )
        self.web.force_login(self.user)
        dash = self.web.get(reverse('creator_dashboard'))
        self.assertEqual(dash.status_code, 200)
        self.assertContains(dash, 'Sneha OptOut')
        self.assertContains(dash, 'Basic')

        pub = self.web.get(reverse('creator_public_profile', kwargs={'slug': profile.slug}))
        self.assertEqual(pub.status_code, 200)
        self.assertContains(pub, 'noindex, nofollow')

        # Request verification sets status to pending (never verified directly)
        vr = self.web.post(reverse('creator_request_verification'))
        self.assertEqual(vr.status_code, 302)
        profile.refresh_from_db()
        self.assertEqual(profile.verification_status, 'pending')

    def test_dashboard_api_payload(self):
        profile = CreatorProfile.objects.create(user=self.user, display_name='Sneha Dash', city='Hyderabad')
        CreatorRateCard.objects.create(creator=profile, service_type='youtube_shorts', price=Decimal('5000.00'))
        self.api.force_authenticate(user=self.user)
        resp = self.api.get(reverse('api_creator_dashboard'))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertTrue(resp.data['has_profile'])
        self.assertEqual(resp.data['stats']['rate_cards_count'], 1)
