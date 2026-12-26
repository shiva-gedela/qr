"""
apps/creators/services.py

Helper services for seeding default creator categories and computing
plan-aware quotas/entitlements for creators.
"""

from apps.subscriptions.models import Subscription
from .models import CreatorCategory

DEFAULT_CATEGORIES = [
    ('Technology', 'bi-cpu', 'Tech reviews, apps, gadgets, and software tutorials.'),
    ('Fashion', 'bi-bag-heart', 'Style guides, ethnic wear, streetwear, and beauty.'),
    ('Food', 'bi-cup-hot', 'Restaurants, cafes, street food, and recipes.'),
    ('Travel', 'bi-compass', 'City guides, stays, adventures, and weekend getaways.'),
    ('Education', 'bi-mortarboard', 'Study tips, career coaching, and skill building.'),
    ('Lifestyle', 'bi-stars', 'Daily vlogs, home decor, parenting, and wellness.'),
    ('Gaming', 'bi-controller', 'Esports, streaming, gameplay, and gaming gear.'),
    ('Fitness', 'bi-heart-pulse', 'Workouts, nutrition, gyms, and active living.'),
    ('Entertainment', 'bi-film', 'Comedy, cinema, music, and pop culture.'),
    ('Business', 'bi-briefcase', 'Startups, finance, SaaS, and entrepreneurship.'),
]


def seed_creator_categories():
    """Ensure the 10 core marketplace content categories exist."""
    categories = []
    for idx, (name, icon, desc) in enumerate(DEFAULT_CATEGORIES, start=1):
        cat, _ = CreatorCategory.objects.update_or_create(
            name=name,
            defaults={'icon': icon, 'description': desc, 'order': idx, 'is_active': True},
        )
        categories.append(cat)
    return categories


def get_active_creator_subscription(user):
    """Return user's active creator-audience subscription or None."""
    if not user or not user.is_authenticated:
        return None
    return (
        Subscription.objects.select_related('plan')
        .filter(user=user, status='active', plan__audience='creator')
        .order_by('-created_at')
        .first()
    )


def get_creator_limits(user):
    """Return effective marketplace limits for a creator (safe defaults when unsubscribed)."""
    sub = get_active_creator_subscription(user)
    if sub and sub.is_valid() and sub.plan.limits_json:
        return sub.plan.limits_json
    return {
        'max_portfolio_items': 3,
        'max_collab_requests_per_month': 2,
        'visibility_tier': 0,
        'advanced_analytics': False,
    }
