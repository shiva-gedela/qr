from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from apps.business.models import Business
from apps.business.services import get_business_limits
from .forms import CampaignForm
from .models import Campaign


def campaign_marketplace(request):
    qs = Campaign.objects.filter(status='open', moderation_status='approved').select_related('business')
    q = request.GET.get('q', '').strip()
    city = request.GET.get('city', '').strip()
    platform = request.GET.get('platform', '').strip()
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q) | Q(business__name__icontains=q))
    if city:
        qs = qs.filter(target_location__icontains=city)
    if platform:
        qs = qs.filter(platform=platform)
    return render(request, 'campaigns/campaign_marketplace.html', {
        'campaigns': qs,
        'q': q,
        'city': city,
        'platform': platform,
    })


def campaign_detail(request, slug):
    campaign = get_object_or_404(Campaign.objects.select_related('business'), slug=slug)
    is_owner = request.user.is_authenticated and campaign.business.owner == request.user
    if campaign.moderation_status != 'approved' and not is_owner and not request.user.is_staff:
        return redirect('campaign_marketplace')
    return render(request, 'campaigns/campaign_detail.html', {
        'campaign': campaign,
        'is_owner': is_owner,
    })


@login_required
def my_campaigns(request):
    campaigns = Campaign.objects.filter(business__owner=request.user).select_related('business')
    limits = get_business_limits(request.user)
    return render(request, 'campaigns/my_campaigns.html', {
        'campaigns': campaigns,
        'limits': limits,
    })


@login_required
def campaign_create(request):
    if not Business.objects.filter(owner=request.user).exists():
        messages.info(request, 'Please create a business profile first before launching a campaign.')
        return redirect('business_create')

    limits = get_business_limits(request.user)
    max_active = limits.get('max_active_campaigns', 1)
    active_count = Campaign.objects.filter(business__owner=request.user, status__in=('open', 'in_progress')).count()

    if request.method == 'POST':
        form = CampaignForm(request.POST, user=request.user)
        if form.is_valid():
            campaign = form.save(commit=False)
            if campaign.status in ('open', 'in_progress') and active_count >= max_active:
                messages.warning(request, f'Your plan allows {max_active} active campaign(s). Saved as Draft — upgrade to publish.')
                campaign.status = 'draft'
            campaign.save()
            messages.success(request, f'Campaign "{campaign.title}" saved!')
            return redirect('campaign_detail', slug=campaign.slug)
    else:
        form = CampaignForm(user=request.user, initial={'target_location': 'Hyderabad'})

    return render(request, 'campaigns/campaign_form.html', {
        'form': form,
        'max_active': max_active,
        'active_count': active_count,
    })
