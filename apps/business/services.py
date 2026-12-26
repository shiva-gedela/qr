"""
apps/business/services.py

Plan-aware quota and subscription helpers for Business / Advertiser accounts.
"""

from apps.subscriptions.models import Subscription


def get_active_business_subscription(user):
    """Return user's active business-audience subscription or None."""
    if not user or not user.is_authenticated:
        return None
    return (
        Subscription.objects.select_related('plan')
        .filter(user=user, status='active', plan__audience='business')
        .order_by('-created_at')
        .first()
    )


def get_business_limits(user):
    """Return effective advertiser limits (safe defaults when unsubscribed)."""
    sub = get_active_business_subscription(user)
    if sub and sub.is_valid() and sub.plan.limits_json:
        return sub.plan.limits_json
    return {
        'max_active_campaigns': 1,
        'max_collab_requests_per_month': 2,
        'advanced_filters': False,
        'lead_management': False,
        'visibility_tier': 0,
    }
