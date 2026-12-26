from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.creators.models import CreatorCategory, CreatorProfile, CreatorRateCard
from apps.creators.services import seed_creator_categories
from apps.social_accounts.models import SocialAccount
from apps.subscriptions.services import seed_default_plans
from .models import SavedCreator

User = get_user_model()


class MarketplacePhase4Tests(TestCase):
    def setUp(self):
        seed_default_plans()
        seed_creator_categories()
        self.user = User.objects.create_user(username='brand1', email='brand1@example.com', password='Password123!')
        u1 = User.objects.create_user(username='c1', email='c1@example.com', password='Password123!')
        u2 = User.objects.create_user(username='c2', email='c2@example.com', password='Password123!')

        food = CreatorCategory.objects.get(name='Food')
        tech = CreatorCategory.objects.get(name='Technology')

        self.c1 = CreatorProfile.objects.create(
            user=u1, display_name='Hyd Food Star', city='Hyderabad', verification_status='verified',
            is_featured=True, allow_public_indexing=True,
        )
        self.c1.categories.add(food)
        SocialAccount.objects.create(
            creator=self.c1, platform='instagram', handle='@hydfood', profile_url='https://instagram.com/hydfood',
            followers_count=50000, metric_source='manual_entry',
        )
        CreatorRateCard.objects.create(creator=self.c1, service_type='instagram_reel', price=Decimal('4000.00'))

        self.c2 = CreatorProfile.objects.create(
            user=u2, display_name='Bengaluru Tech Guru', city='Bengaluru', verification_status='unverified',
            allow_public_indexing=False,
        )
        self.c2.categories.add(tech)
        SocialAccount.objects.create(
            creator=self.c2, platform='youtube', handle='@blrtech', profile_url='https://youtube.com/@blrtech',
            followers_count=8000, metric_source='manual_entry',
        )
        CreatorRateCard.objects.create(creator=self.c2, service_type='youtube_video', price=Decimal('15000.00'))

        self.api = APIClient()
        self.web = Client()

    def test_marketplace_filters_api(self):
        # Filter by city + verified + max_budget
        resp = self.api.get(reverse('api_marketplace_creators'), {
            'city': 'Hyderabad', 'verified': 'true', 'max_budget': '5000', 'min_followers': '20000',
        })
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        results = resp.data.get('results', resp.data)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['display_name'], 'Hyd Food Star')

        # Filter by platform
        yt = self.api.get(reverse('api_marketplace_creators'), {'platform': 'youtube'})
        yt_res = yt.data.get('results', yt.data)
        self.assertEqual(len(yt_res), 1)
        self.assertEqual(yt_res[0]['display_name'], 'Bengaluru Tech Guru')

    def test_shortlist_toggle_api(self):
        self.api.force_authenticate(user=self.user)
        url = reverse('api_marketplace_toggle_save', kwargs={'creator_id': self.c1.pk})
        add = self.api.post(url)
        self.assertEqual(add.status_code, status.HTTP_201_CREATED)
        self.assertTrue(add.data['saved'])
        self.assertEqual(SavedCreator.objects.filter(user=self.user).count(), 1)

        rem = self.api.post(url)
        self.assertEqual(rem.status_code, status.HTTP_200_OK)
        self.assertFalse(rem.data['saved'])

    def test_public_marketplace_and_seo_pages(self):
        for name in [
            'explore_creators', 'how_it_works', 'for_influencers', 'for_businesses',
            'hyderabad_marketplace', 'contact_page', 'help_center',
            'terms_page', 'privacy_page', 'refund_policy_page',
        ]:
            resp = self.web.get(reverse(name))
            self.assertEqual(resp.status_code, 200, f'Failed page: {name}')

        # Sitemap must include opt-in creator and exclude opt-out creator
        sm = self.web.get('/sitemap.xml')
        self.assertEqual(sm.status_code, 200)
        self.assertContains(sm, self.c1.slug)
        self.assertNotContains(sm, self.c2.slug)
