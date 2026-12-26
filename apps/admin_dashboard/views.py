from decimal import Decimal
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.business.models import Business
from apps.campaigns.models import Campaign
from apps.collaborations.models import Dispute
from apps.creators.models import CreatorProfile
from apps.payments.models import CampaignPayment, RefundRecord
from apps.reviews.models import Review
from apps.subscriptions.models import AuditLog, Payment, Subscription, SubscriptionPlan

User = get_user_model()


def _dec(val):
    return Decimal(str(val or 0)).quantize(Decimal('0.01'))


@staff_member_required
def marketplace_admin_overview(request):
    sub_revenue = _dec(Payment.objects.filter(status='captured').aggregate(s=Sum('amount'))['s'])
    cmp_qs = CampaignPayment.objects.filter(status__in=('captured', 'released'))
    campaign_gross = _dec(cmp_qs.aggregate(s=Sum('gross_amount'))['s'])
    commission_revenue = _dec(cmp_qs.aggregate(s=Sum('commission_amount'))['s'])
    gateway_fees = _dec(cmp_qs.aggregate(s=Sum('gateway_fee'))['s'])
    refunds_total = _dec(RefundRecord.objects.filter(status='processed').aggregate(s=Sum('amount'))['s'])
    net_platform_revenue = (sub_revenue + commission_revenue - gateway_fees - refunds_total).quantize(Decimal('0.01'))

    context = {
        'total_users': User.objects.count(),
        'total_creators': CreatorProfile.objects.count(),
        'pending_creators': CreatorProfile.objects.filter(verification_status='pending').count(),
        'total_businesses': Business.objects.count(),
        'pending_businesses': Business.objects.filter(verification_status='pending').count(),
        'active_subscriptions': Subscription.objects.filter(status='active').count(),
        'active_campaigns': Campaign.objects.filter(status__in=('open', 'in_progress')).count(),
        'completed_campaigns': Campaign.objects.filter(status='completed').count(),
        'open_disputes': Dispute.objects.filter(status__in=('open', 'under_review')).count(),
        'sub_revenue': sub_revenue,
        'campaign_gross': campaign_gross,
        'commission_revenue': commission_revenue,
        'gateway_fees': gateway_fees,
        'refunds_total': refunds_total,
        'net_platform_revenue': net_platform_revenue,
        'recent_logs': AuditLog.objects.select_related('user').order_by('-created_at')[:12],
    }
    return render(request, 'marketplace_admin/overview.html', context)


@staff_member_required
def admin_creators_queue(request):
    creators = CreatorProfile.objects.select_related('user').order_by('-verification_status', '-created_at')
    return render(request, 'marketplace_admin/creators.html', {'creators': creators})


@staff_member_required
@require_POST
def admin_creator_verify_action(request, pk, decision):
    creator = get_object_or_404(CreatorProfile, pk=pk)
    if decision == 'verify':
        creator.verification_status = 'verified'
        action = 'CREATOR_VERIFY'
    elif decision == 'reject':
        creator.verification_status = 'rejected'
        action = 'CREATOR_REJECT'
    else:
        return redirect('marketplace_admin_creators')
    creator.save(update_fields=['verification_status', 'updated_at'])
    AuditLog.objects.create(
        user=request.user, action=action, resource_type='CreatorProfile',
        resource_id=str(creator.pk), ip_address=request.META.get('REMOTE_ADDR', ''),
        details=f'Admin set {creator.display_name} verification to {creator.verification_status}.',
    )
    messages.success(request, f'{creator.display_name} marked as {creator.verification_status}.')
    return redirect('marketplace_admin_creators')


@staff_member_required
def admin_businesses_queue(request):
    businesses = Business.objects.select_related('owner').order_by('-verification_status', '-created_at')
    return render(request, 'marketplace_admin/businesses.html', {'businesses': businesses})


@staff_member_required
@require_POST
def admin_business_verify_action(request, pk, decision):
    biz = get_object_or_404(Business, pk=pk)
    if decision == 'verify':
        biz.verification_status = 'verified'
        biz.is_verified = True
    elif decision == 'reject':
        biz.verification_status = 'rejected'
        biz.is_verified = False
    else:
        return redirect('marketplace_admin_businesses')
    biz.save(update_fields=['verification_status', 'is_verified', 'updated_at'])
    AuditLog.objects.create(
        user=request.user, action='BUSINESS_VERIFY', resource_type='Business',
        resource_id=str(biz.pk), ip_address=request.META.get('REMOTE_ADDR', ''),
        details=f'Admin set {biz.name} verification to {biz.verification_status}.',
    )
    messages.success(request, f'{biz.name} marked as {biz.verification_status}.')
    return redirect('marketplace_admin_businesses')


@staff_member_required
def admin_campaigns_queue(request):
    campaigns = Campaign.objects.select_related('business').order_by('-created_at')
    return render(request, 'marketplace_admin/campaigns.html', {'campaigns': campaigns})


@staff_member_required
@require_POST
def admin_campaign_moderate(request, pk, decision):
    campaign = get_object_or_404(Campaign, pk=pk)
    if decision in ('approved', 'rejected'):
        campaign.moderation_status = decision
        campaign.save(update_fields=['moderation_status', 'updated_at'])
        AuditLog.objects.create(
            user=request.user, action='CAMPAIGN_MODERATE', resource_type='Campaign',
            resource_id=str(campaign.pk), ip_address=request.META.get('REMOTE_ADDR', ''),
            details=f'Campaign "{campaign.title}" moderated as {decision}.',
        )
        messages.success(request, f'Campaign "{campaign.title}" set to {decision}.')
    return redirect('marketplace_admin_campaigns')


@staff_member_required
def admin_disputes_queue(request):
    disputes = Dispute.objects.select_related('collaboration__campaign', 'collaboration__creator', 'raised_by').order_by('-created_at')
    return render(request, 'marketplace_admin/disputes.html', {'disputes': disputes})


@staff_member_required
@require_POST
def admin_dispute_resolve(request, pk):
    dispute = get_object_or_404(Dispute, pk=pk)
    resolution = request.POST.get('status', 'closed')
    notes = request.POST.get('resolution_notes', '').strip()[:1000]
    if resolution in ('resolved_refund', 'resolved_release', 'closed'):
        dispute.status = resolution
        dispute.resolution_notes = notes
        dispute.resolved_by = request.user
        dispute.resolved_at = timezone.now()
        dispute.save(update_fields=['status', 'resolution_notes', 'resolved_by', 'resolved_at'])
        AuditLog.objects.create(
            user=request.user, action='DISPUTE_RESOLVE', resource_type='Dispute',
            resource_id=str(dispute.pk), ip_address=request.META.get('REMOTE_ADDR', ''),
            details=f'Dispute #{dispute.pk} resolved as {resolution}. {notes}',
        )
        messages.success(request, f'Dispute #{dispute.pk} resolved ({resolution}).')
    return redirect('marketplace_admin_disputes')


@staff_member_required
def admin_plans_view(request):
    plans = SubscriptionPlan.objects.all().order_by('audience', 'order', 'price')
    return render(request, 'marketplace_admin/plans.html', {'plans': plans})


@staff_member_required
@require_POST
def admin_plan_update(request, pk):
    plan = get_object_or_404(SubscriptionPlan, pk=pk)
    try:
        plan.price = Decimal(request.POST.get('price', plan.price))
        ann = request.POST.get('annual_price', '').strip()
        plan.annual_price = Decimal(ann) if ann else None
        plan.commission_percent = Decimal(request.POST.get('commission_percent', plan.commission_percent))
        plan.save(update_fields=['price', 'annual_price', 'commission_percent', 'updated_at'])
        AuditLog.objects.create(
            user=request.user, action='PLAN_UPDATED', resource_type='SubscriptionPlan',
            resource_id=str(plan.pk), ip_address=request.META.get('REMOTE_ADDR', ''),
            details=f'Updated {plan.code}: price=₹{plan.price}, annual=₹{plan.annual_price}, commission={plan.commission_percent}%',
        )
        messages.success(request, f'Updated plan "{plan.name}".')
    except Exception:
        messages.error(request, 'Invalid numeric values provided.')
    return redirect('marketplace_admin_plans')
