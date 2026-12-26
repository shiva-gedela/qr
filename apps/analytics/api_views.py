from decimal import Decimal
from django.db.models import Sum
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.campaigns.models import Campaign
from apps.collaborations.models import CollaborationRequest
from apps.creators.models import CreatorProfile
from apps.payments.models import CampaignPayment


class MyAnalyticsAPIView(APIView):
    """GET /api/analytics/me/ - Real DB KPIs for authenticated Creator and/or Business user."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        creator = CreatorProfile.objects.filter(user=user).first()
        biz_campaigns = Campaign.objects.filter(business__owner=user)
        biz_spend = CampaignPayment.objects.filter(
            payer=user, status__in=('captured', 'released')
        ).aggregate(s=Sum('gross_amount'))['s'] or Decimal('0.00')
        cr_earnings = CampaignPayment.objects.filter(
            collaboration__creator__user=user, status__in=('captured', 'released')
        ).aggregate(s=Sum('creator_net_amount'))['s'] or Decimal('0.00')

        return Response({
            'creator': {
                'has_profile': creator is not None,
                'completed_campaigns': creator.completed_campaigns_count if creator else 0,
                'rating_avg': f'{creator.rating_avg:.2f}' if creator else '0.00',
                'review_count': creator.review_count if creator else 0,
                'net_earnings_inr': f'{Decimal(str(cr_earnings)):.2f}',
                'active_collaborations': CollaborationRequest.objects.filter(creator__user=user, status__in=('accepted', 'funded', 'submitted')).count(),
            },
            'business': {
                'total_campaigns': biz_campaigns.count(),
                'active_campaigns': biz_campaigns.filter(status__in=('open', 'in_progress')).count(),
                'total_campaign_spend_inr': f'{Decimal(str(biz_spend)):.2f}',
                'total_collaborations': CollaborationRequest.objects.filter(campaign__business__owner=user).count(),
            },
        })
