from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.business.models import Business
from apps.creators.models import CreatorCategory, CreatorProfile
from apps.creators.services import seed_creator_categories
from apps.subscriptions.models import SubscriptionPlan
from apps.subscriptions.services import seed_default_plans
from .models import SavedCreator
from .services import search_creators


def _ensure_plans_and_categories():
    if not CreatorCategory.objects.exists():
        seed_creator_categories()
    if SubscriptionPlan.objects.filter(audience__in=('creator', 'business')).count() < 6:
        seed_default_plans()


def explore_creators(request):
    """Public Influencer Discovery Marketplace with search and multi-facet filters."""
    _ensure_plans_and_categories()
    creators = search_creators(request.GET)
    categories = CreatorCategory.objects.filter(is_active=True).order_by('order', 'name')
    saved_ids = set()
    if request.user.is_authenticated:
        saved_ids = set(SavedCreator.objects.filter(user=request.user).values_list('creator_id', flat=True))

    return render(request, 'marketplace/explore_creators.html', {
        'creators': creators,
        'categories': categories,
        'saved_ids': saved_ids,
        'filters': {
            'q': request.GET.get('q', ''),
            'category': request.GET.get('category', ''),
            'city': request.GET.get('city', ''),
            'platform': request.GET.get('platform', ''),
            'min_followers': request.GET.get('min_followers', ''),
            'max_budget': request.GET.get('max_budget', ''),
            'verified': request.GET.get('verified', ''),
            'availability': request.GET.get('availability', ''),
            'sort': request.GET.get('sort', 'featured'),
        },
        'result_count': creators.count(),
    })


@login_required
def saved_creators(request):
    """List shortlisted creators for the authenticated user."""
    items = (
        SavedCreator.objects.filter(user=request.user)
        .select_related('creator')
        .prefetch_related('creator__categories', 'creator__social_accounts', 'creator__rate_cards')
    )
    return render(request, 'marketplace/saved_creators.html', {'items': items})


@login_required
@require_POST
def toggle_save_creator(request, creator_id):
    creator = get_object_or_404(CreatorProfile, pk=creator_id, is_active=True)
    existing = SavedCreator.objects.filter(user=request.user, creator=creator).first()
    if existing:
        existing.delete()
        messages.info(request, f'Removed {creator.display_name} from your shortlist.')
    else:
        SavedCreator.objects.create(user=request.user, creator=creator)
        messages.success(request, f'Saved {creator.display_name} to your shortlist.')
    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or '/marketplace/creators/'
    return redirect(next_url)


def how_it_works(request):
    return render(request, 'marketplace/how_it_works.html')


def for_influencers(request):
    _ensure_plans_and_categories()
    plans = SubscriptionPlan.objects.filter(audience='creator', is_active=True).order_by('order', 'price')
    return render(request, 'marketplace/for_influencers.html', {'plans': plans})


def for_businesses(request):
    _ensure_plans_and_categories()
    plans = SubscriptionPlan.objects.filter(audience='business', is_active=True).order_by('order', 'price')
    return render(request, 'marketplace/for_businesses.html', {'plans': plans})


def hyderabad_marketplace(request):
    """SEO landing page dedicated to QRouteX's Hyderabad, Telangana launch."""
    _ensure_plans_and_categories()
    creators = (
        CreatorProfile.objects.filter(is_active=True, city__icontains='Hyderabad')
        .prefetch_related('categories', 'social_accounts', 'rate_cards')[:12]
    )
    businesses = Business.objects.filter(is_active=True, city__icontains='Hyderabad')[:6]
    categories = CreatorCategory.objects.filter(is_active=True).order_by('order', 'name')
    return render(request, 'marketplace/hyderabad.html', {
        'creators': creators,
        'businesses': businesses,
        'categories': categories,
    })


def contact_page(request):
    return render(request, 'marketplace/contact.html')


def help_center(request):
    return render(request, 'marketplace/help_center.html')


def legal_page(request, page_type):
    meta = {
        'terms': ('Terms and Conditions', 'Platform usage rules, creator/business responsibilities, ASCI disclosure expectations, and dispute terms.'),
        'privacy': ('Privacy Policy', 'How QRouteX collects, protects, and deletes account data with consent tracking.'),
        'refund': ('Refund and Cancellation Policy', 'Subscription cancellation, campaign refund rules, and dispute resolution workflow.'),
    }
    title, subtitle = meta.get(page_type, meta['terms'])
    return render(request, 'marketplace/legal_page.html', {
        'page_type': page_type,
        'page_title': title,
        'page_subtitle': subtitle,
    })
