from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.social_accounts.models import SocialAccount, SocialMetricSnapshot
from apps.subscriptions.models import SubscriptionPlan, AuditLog
from apps.subscriptions.services import seed_default_plans
from .forms import (
    CreatorProfileForm,
    SocialAccountForm,
    CreatorRateCardForm,
    CreatorPortfolioItemForm,
)
from .models import CreatorProfile, CreatorRateCard, CreatorPortfolioItem
from .services import seed_creator_categories, get_active_creator_subscription, get_creator_limits


@login_required
def creator_dashboard(request):
    seed_creator_categories()
    profile = (
        CreatorProfile.objects.filter(user=request.user)
        .prefetch_related('categories', 'social_accounts', 'rate_cards', 'portfolio_items')
        .first()
    )
    if not profile:
        return redirect('creator_profile_edit')

    active_sub = get_active_creator_subscription(request.user)
    limits = get_creator_limits(request.user)
    creator_plans = SubscriptionPlan.objects.filter(audience='creator', is_active=True).order_by('order', 'price')
    if not creator_plans.exists():
        seed_default_plans()
        creator_plans = SubscriptionPlan.objects.filter(audience='creator', is_active=True).order_by('order', 'price')

    return render(request, 'creators/dashboard.html', {
        'profile': profile,
        'active_sub': active_sub,
        'limits': limits,
        'creator_plans': creator_plans,
        'social_accounts': profile.social_accounts.all(),
        'rate_cards': profile.rate_cards.all(),
        'portfolio_items': profile.portfolio_items.all(),
    })


@login_required
def creator_profile_edit(request):
    seed_creator_categories()
    profile = CreatorProfile.objects.filter(user=request.user).first()
    is_new = profile is None
    if request.method == 'POST':
        form = CreatorProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.user = request.user
            obj.save()
            form.save_m2m()
            user = request.user
            if not user.is_creator:
                user.is_creator = True
                if user.primary_role == 'general':
                    user.primary_role = 'creator'
                user.save(update_fields=['is_creator', 'primary_role', 'updated_at'])
            messages.success(
                request,
                'Creator profile created!' if is_new else 'Creator profile updated successfully.'
            )
            return redirect('creator_dashboard')
    else:
        initial = {}
        if is_new:
            initial = {
                'display_name': request.user.get_full_name(),
                'city': request.user.city or 'Hyderabad',
                'state': 'Telangana',
                'bio': request.user.bio,
            }
        form = CreatorProfileForm(instance=profile, initial=initial)

    return render(request, 'creators/profile_form.html', {
        'form': form,
        'profile': profile,
        'is_new': is_new,
    })


@login_required
def creator_social_accounts(request):
    profile = CreatorProfile.objects.filter(user=request.user).first()
    if not profile:
        messages.info(request, 'Please complete your Creator profile first.')
        return redirect('creator_profile_edit')

    if request.method == 'POST':
        form = SocialAccountForm(request.POST)
        if form.is_valid():
            acc = form.save(commit=False)
            acc.creator = profile
            acc.metric_source = 'manual_entry'
            acc.verification_status = 'unverified'
            acc.save()
            SocialMetricSnapshot.objects.create(
                social_account=acc,
                followers_count=acc.followers_count,
                engagement_rate=acc.engagement_rate,
                avg_views=acc.avg_views,
                metric_source='manual_entry',
            )
            messages.success(request, f'{acc.get_platform_display()} link saved as self-reported.')
            return redirect('creator_social_accounts')
    else:
        form = SocialAccountForm()

    return render(request, 'creators/social_accounts.html', {
        'profile': profile,
        'form': form,
        'accounts': profile.social_accounts.all(),
    })


@login_required
@require_POST
def creator_social_account_delete(request, pk):
    acc = get_object_or_404(SocialAccount, pk=pk, creator__user=request.user)
    acc.delete()
    messages.success(request, 'Social account link removed.')
    return redirect('creator_social_accounts')


@login_required
def creator_rate_cards(request):
    profile = CreatorProfile.objects.filter(user=request.user).first()
    if not profile:
        return redirect('creator_profile_edit')

    if request.method == 'POST':
        form = CreatorRateCardForm(request.POST)
        if form.is_valid():
            card = form.save(commit=False)
            card.creator = profile
            card.save()
            messages.success(request, f'Added rate card: {card.display_title} (₹{card.price:,.0f}).')
            return redirect('creator_rate_cards')
    else:
        form = CreatorRateCardForm()

    return render(request, 'creators/rate_cards.html', {
        'profile': profile,
        'form': form,
        'rate_cards': profile.rate_cards.all(),
    })


@login_required
@require_POST
def creator_rate_card_delete(request, pk):
    card = get_object_or_404(CreatorRateCard, pk=pk, creator__user=request.user)
    card.delete()
    messages.success(request, 'Rate card deleted.')
    return redirect('creator_rate_cards')


@login_required
def creator_portfolio(request):
    profile = CreatorProfile.objects.filter(user=request.user).first()
    if not profile:
        return redirect('creator_profile_edit')

    limits = get_creator_limits(request.user)
    max_items = limits.get('max_portfolio_items', 3)
    current_count = profile.portfolio_items.count()

    if request.method == 'POST':
        if current_count >= max_items:
            messages.warning(request, f'Your current plan supports up to {max_items} portfolio items. Upgrade to add more.')
            return redirect('creator_portfolio')
        form = CreatorPortfolioItemForm(request.POST, request.FILES)
        if form.is_valid():
            item = form.save(commit=False)
            item.creator = profile
            item.is_manual_metric = True
            item.save()
            messages.success(request, f'Added portfolio item: {item.title}.')
            return redirect('creator_portfolio')
    else:
        form = CreatorPortfolioItemForm()

    return render(request, 'creators/portfolio.html', {
        'profile': profile,
        'form': form,
        'items': profile.portfolio_items.all(),
        'max_items': max_items,
        'current_count': current_count,
    })


@login_required
@require_POST
def creator_portfolio_delete(request, pk):
    item = get_object_or_404(CreatorPortfolioItem, pk=pk, creator__user=request.user)
    item.delete()
    messages.success(request, 'Portfolio item removed.')
    return redirect('creator_portfolio')


@login_required
@require_POST
def creator_request_verification(request):
    profile = get_object_or_404(CreatorProfile, user=request.user)
    if profile.verification_status == 'verified':
        messages.info(request, 'Your creator profile is already verified.')
    else:
        profile.verification_status = 'pending'
        profile.save(update_fields=['verification_status', 'updated_at'])
        AuditLog.objects.create(
            user=request.user,
            action='ROLE_UPDATED',
            resource_type='CreatorProfile',
            resource_id=str(profile.pk),
            ip_address=request.META.get('REMOTE_ADDR', ''),
            details=f'Creator {profile.display_name} requested verification from dashboard.',
        )
        messages.success(request, 'Verification request submitted! Our team will review your profile.')
    return redirect('creator_dashboard')


def creator_public_profile(request, slug):
    profile = get_object_or_404(
        CreatorProfile.objects.prefetch_related('categories', 'social_accounts', 'rate_cards', 'portfolio_items'),
        slug=slug,
        is_active=True,
    )
    return render(request, 'creators/public_profile.html', {
        'profile': profile,
        'social_accounts': profile.social_accounts.all(),
        'rate_cards': profile.rate_cards.filter(is_active=True),
        'portfolio_items': profile.portfolio_items.all(),
    })
