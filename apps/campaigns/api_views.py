from django.db.models import Q
from rest_framework import generics, permissions
from rest_framework.exceptions import ValidationError

from apps.business.services import get_business_limits
from .models import Campaign
from .serializers import CampaignSerializer


class PublicCampaignMarketplaceAPIView(generics.ListAPIView):
    """GET /api/campaigns/marketplace/ - Public list of open, approved campaigns."""

    serializer_class = CampaignSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = Campaign.objects.filter(status='open', moderation_status='approved').select_related('business')
        q = self.request.query_params.get('q', '').strip()
        city = self.request.query_params.get('city', '').strip()
        platform = self.request.query_params.get('platform', '').strip()
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q) | Q(business__name__icontains=q))
        if city:
            qs = qs.filter(target_location__icontains=city)
        if platform:
            qs = qs.filter(platform=platform)
        return qs


class MyCampaignListCreateAPIView(generics.ListCreateAPIView):
    """GET/POST /api/campaigns/ - Manage campaigns owned by the authenticated business user."""

    serializer_class = CampaignSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Campaign.objects.filter(business__owner=self.request.user).select_related('business')

    def perform_create(self, serializer):
        limits = get_business_limits(self.request.user)
        max_active = limits.get('max_active_campaigns', 1)
        active_count = Campaign.objects.filter(
            business__owner=self.request.user,
            status__in=('open', 'in_progress'),
        ).count()
        req_status = serializer.validated_data.get('status', 'open')
        if req_status in ('open', 'in_progress') and active_count >= max_active:
            raise ValidationError({
                'detail': f'Your current Business plan allows up to {max_active} active campaign(s). Upgrade to launch more.'
            })
        serializer.save(moderation_status='approved')


class MyCampaignDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /api/campaigns/<pk>/ - Owner-only campaign management."""

    serializer_class = CampaignSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Campaign.objects.filter(business__owner=self.request.user).select_related('business')
