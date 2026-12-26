from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from apps.creators.models import CreatorCategory, CreatorProfile, CreatorRateCard, CreatorPortfolioItem
from apps.creators.services import seed_creator_categories
from apps.social_accounts.models import SocialAccount
from apps.subscriptions.services import seed_default_plans

User = get_user_model()

DEMO_CREATORS = [
    {
        'email': 'ananya.food@demo.qroutex.local',
        'first_name': 'Ananya',
        'last_name': 'Reddy',
        'display_name': 'Ananya Hyderabad Foodies',
        'tagline': 'Cafes, biryanis & hidden gems across Jubilee Hills & Banjara Hills',
        'city': 'Hyderabad',
        'state': 'Telangana',
        'languages': ['English', 'Telugu', 'Hindi'],
        'audience_locations': ['Hyderabad', 'Secunderabad', 'Warangal'],
        'categories': ['Food', 'Lifestyle'],
        'verification_status': 'verified',
        'is_featured': True,
        'socials': [
            ('instagram', '@ananyahydfoods', 'https://instagram.com/ananyahydfoods', 48000, Decimal('4.80')),
            ('youtube', '@AnanyaHydFoods', 'https://youtube.com/@AnanyaHydFoods', 19000, Decimal('3.90')),
        ],
        'rates': [
            ('instagram_story', Decimal('1500.00'), 1),
            ('instagram_reel', Decimal('5500.00'), 3),
            ('youtube_shorts', Decimal('4500.00'), 3),
        ],
    },
    {
        'email': 'karthik.tech@demo.qroutex.local',
        'first_name': 'Karthik',
        'last_name': 'Varma',
        'display_name': 'Karthik Tech Telugu',
        'tagline': 'Gadget reviews, apps & HITEC City startup showcases in Telugu & English',
        'city': 'Hyderabad',
        'state': 'Telangana',
        'languages': ['Telugu', 'English'],
        'audience_locations': ['Hyderabad', 'Vijayawada', 'Visakhapatnam'],
        'categories': ['Technology', 'Business'],
        'verification_status': 'verified',
        'is_featured': True,
        'socials': [
            ('youtube', '@KarthikTechTelugu', 'https://youtube.com/@KarthikTechTelugu', 112000, Decimal('5.20')),
            ('x', '@karthiktechhyd', 'https://x.com/karthiktechhyd', 14500, Decimal('2.40')),
        ],
        'rates': [
            ('youtube_shorts', Decimal('7500.00'), 3),
            ('youtube_video', Decimal('18000.00'), 7),
            ('x_post', Decimal('2500.00'), 1),
        ],
    },
    {
        'email': 'meghana.style@demo.qroutex.local',
        'first_name': 'Meghana',
        'last_name': 'Rao',
        'display_name': 'Meghana Style Studio',
        'tagline': 'Ethnic fashion, bridal boutiques & lifestyle reels in Gachibowli',
        'city': 'Hyderabad',
        'state': 'Telangana',
        'languages': ['English', 'Telugu', 'Hindi'],
        'audience_locations': ['Hyderabad', 'Bengaluru'],
        'categories': ['Fashion', 'Lifestyle'],
        'verification_status': 'unverified',
        'is_featured': False,
        'socials': [
            ('instagram', '@meghanastylestudio', 'https://instagram.com/meghanastylestudio', 26500, Decimal('4.10')),
        ],
        'rates': [
            ('instagram_story', Decimal('1200.00'), 1),
            ('instagram_post', Decimal('3000.00'), 2),
            ('instagram_reel', Decimal('4200.00'), 3),
        ],
    },
    {
        'email': 'rohit.fitness@demo.qroutex.local',
        'first_name': 'Rohit',
        'last_name': 'Goud',
        'display_name': 'Rohit Fit Hyd',
        'tagline': 'Gym transformations, nutrition brands & wellness events',
        'city': 'Hyderabad',
        'state': 'Telangana',
        'languages': ['Hindi', 'English', 'Telugu'],
        'audience_locations': ['Hyderabad', 'Secunderabad'],
        'categories': ['Fitness', 'Lifestyle'],
        'verification_status': 'pending',
        'is_featured': False,
        'socials': [
            ('instagram', '@rohitfithyd', 'https://instagram.com/rohitfithyd', 33000, Decimal('5.05')),
            ('facebook', 'RohitFitHyd', 'https://facebook.com/RohitFitHyd', 9500, None),
        ],
        'rates': [
            ('instagram_reel', Decimal('3800.00'), 2),
            ('facebook_post', Decimal('1800.00'), 2),
        ],
    },
]


class Command(BaseCommand):
    help = 'Seeds demo Hyderabad creators (clearly marked manual_entry) for Marketplace testing'

    def handle(self, *args, **options):
        seed_default_plans()
        seed_creator_categories()
        created = 0
        for item in DEMO_CREATORS:
            user, _ = User.objects.get_or_create(
                email=item['email'],
                defaults={
                    'username': item['email'].split('@')[0],
                    'first_name': item['first_name'],
                    'last_name': item['last_name'],
                    'city': item['city'],
                    'primary_role': 'creator',
                    'is_creator': True,
                    'email_verified': True,
                },
            )
            profile, is_new = CreatorProfile.objects.get_or_create(
                user=user,
                defaults={
                    'display_name': item['display_name'],
                    'tagline': item['tagline'],
                    'bio': f"Demo Hyderabad creator profile for QRouteX local marketplace testing. Metrics are self-reported.",
                    'city': item['city'],
                    'state': item['state'],
                    'languages': item['languages'],
                    'audience_locations': item['audience_locations'],
                    'verification_status': item['verification_status'],
                    'is_featured': item['is_featured'],
                    'availability_status': 'available',
                    'allow_public_indexing': True,
                },
            )
            if is_new:
                created += 1
            for cat_name in item['categories']:
                cat = CreatorCategory.objects.filter(name=cat_name).first()
                if cat:
                    profile.categories.add(cat)
            for platform, handle, url, followers, eng in item['socials']:
                SocialAccount.objects.get_or_create(
                    creator=profile,
                    platform=platform,
                    handle=handle,
                    defaults={
                        'profile_url': url,
                        'followers_count': followers,
                        'engagement_rate': eng,
                        'metric_source': 'manual_entry',
                        'verification_status': 'unverified',
                    },
                )
            for svc, price, days in item['rates']:
                CreatorRateCard.objects.get_or_create(
                    creator=profile,
                    service_type=svc,
                    defaults={'price': price, 'turnaround_days': days, 'is_active': True},
                )
            CreatorPortfolioItem.objects.get_or_create(
                creator=profile,
                title=f"Sample Hyderabad Promo — {item['display_name']}",
                defaults={
                    'brand_name': 'Local Demo Brand',
                    'platform': item['socials'][0][0],
                    'result_summary': 'Self-reported demo showcase item',
                    'is_manual_metric': True,
                    'is_highlighted': item['is_featured'],
                },
            )
        self.stdout.write(self.style.SUCCESS(f'Demo marketplace seed complete ({created} new creators added).'))
