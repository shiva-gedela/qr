from rest_framework import generics, permissions
from rest_framework.exceptions import ValidationError
from apps.creators.models import CreatorProfile
from .models import SocialAccount, SocialMetricSnapshot
from .serializers import SocialAccountSerializer


class SocialAccountListCreateAPIView(generics.ListCreateAPIView):
    """GET/POST /api/social-accounts/ - Manage authenticated creator's social links."""

    serializer_class = SocialAccountSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return SocialAccount.objects.filter(creator__user=self.request.user).order_by('platform', '-created_at')

    def perform_create(self, serializer):
        profile = CreatorProfile.objects.filter(user=self.request.user).first()
        if not profile:
            raise ValidationError({'detail': 'Create a Creator Profile first before adding social accounts.'})
        account = serializer.save(
            creator=profile,
            metric_source='manual_entry',
            verification_status='unverified',
        )
        SocialMetricSnapshot.objects.create(
            social_account=account,
            followers_count=account.followers_count,
            engagement_rate=account.engagement_rate,
            avg_views=account.avg_views,
            metric_source='manual_entry',
        )


class SocialAccountDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /api/social-accounts/<pk>/ - Strictly owner-only."""

    serializer_class = SocialAccountSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return SocialAccount.objects.filter(creator__user=self.request.user)

    def perform_update(self, serializer):
        # Any manual edit resets metric_source to manual_entry unless synced by official API service
        account = serializer.save(
            metric_source='manual_entry',
            verification_status='unverified',
        )
        SocialMetricSnapshot.objects.create(
            social_account=account,
            followers_count=account.followers_count,
            engagement_rate=account.engagement_rate,
            avg_views=account.avg_views,
            metric_source='manual_entry',
        )
