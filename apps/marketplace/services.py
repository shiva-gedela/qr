"""
apps/marketplace/services.py

Unified creator search, filtering, and ranking service shared by
Django web views and DRF REST APIs.
"""

from decimal import Decimal, InvalidOperation
from django.db.models import Max, Min, Q
from apps.creators.models import CreatorProfile


def _safe_int(val):
    try:
        return int(val) if val not in (None, '') else None
    except (TypeError, ValueError):
        return None


def _safe_decimal(val):
    try:
        return Decimal(str(val)) if val not in (None, '') else None
    except (InvalidOperation, TypeError, ValueError):
        return None


def search_creators(params):
    """
    Filter and rank active CreatorProfile queryset based on query params.
    Supports: q, category, city, platform, min_followers, max_followers,
              max_budget, verified, availability, sort.
    """
    qs = (
        CreatorProfile.objects.filter(is_active=True)
        .prefetch_related('categories', 'social_accounts', 'rate_cards', 'portfolio_items')
        .annotate(
            min_price=Min('rate_cards__price', filter=Q(rate_cards__is_active=True)),
            max_account_followers=Max('social_accounts__followers_count'),
        )
    )

    q = (params.get('q') or '').strip()
    category = (params.get('category') or '').strip()
    city = (params.get('city') or '').strip()
    platform = (params.get('platform') or '').strip().lower()
    availability = (params.get('availability') or '').strip().lower()
    verified = (params.get('verified') or '').strip().lower()
    min_followers = _safe_int(params.get('min_followers'))
    max_followers = _safe_int(params.get('max_followers'))
    max_budget = _safe_decimal(params.get('max_budget'))
    sort = (params.get('sort') or 'featured').strip().lower()

    if q:
        qs = qs.filter(
            Q(display_name__icontains=q)
            | Q(tagline__icontains=q)
            | Q(bio__icontains=q)
            | Q(city__icontains=q)
            | Q(social_accounts__handle__icontains=q)
            | Q(categories__name__icontains=q)
        )
    if category:
        qs = qs.filter(categories__slug=category)
    if city:
        qs = qs.filter(city__icontains=city)
    if platform in ('instagram', 'youtube', 'facebook', 'x'):
        qs = qs.filter(social_accounts__platform=platform)
    if availability in ('available', 'busy', 'unavailable'):
        qs = qs.filter(availability_status=availability)
    if verified in ('true', '1', 'yes'):
        qs = qs.filter(verification_status='verified')
    if min_followers is not None:
        qs = qs.filter(max_account_followers__gte=min_followers)
    if max_followers is not None:
        qs = qs.filter(max_account_followers__lte=max_followers)
    if max_budget is not None:
        qs = qs.filter(min_price__lte=max_budget)

    qs = qs.distinct()

    if sort == 'price_low':
        qs = qs.order_by('min_price', '-is_featured', '-created_at')
    elif sort == 'price_high':
        qs = qs.order_by('-min_price', '-is_featured', '-created_at')
    elif sort == 'followers_high':
        qs = qs.order_by('-max_account_followers', '-is_featured')
    elif sort == 'rating':
        qs = qs.order_by('-rating_avg', '-review_count', '-is_featured')
    else:
        qs = qs.order_by('-is_featured', '-verification_status', '-rating_avg', '-created_at')

    return qs
