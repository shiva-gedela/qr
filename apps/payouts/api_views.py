from django.db.models import Sum
from rest_framework import generics, permissions, serializers
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.creators.models import CreatorProfile
from apps.payments.models import CampaignPayment
from .models import CreatorPayoutAccount, PayoutRecord


class PayoutAccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = CreatorPayoutAccount
        fields = ['id', 'method', 'account_label', 'is_default', 'created_at']
        read_only_fields = ['id', 'created_at']


class PayoutRecordSerializer(serializers.ModelSerializer):
    campaign_title = serializers.CharField(source='campaign_payment.collaboration.campaign.title', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = PayoutRecord
        fields = ['id', 'campaign_payment', 'campaign_title', 'amount', 'status', 'status_display', 'created_at', 'paid_at']
        read_only_fields = fields


class PayoutAccountListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = PayoutAccountSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CreatorPayoutAccount.objects.filter(creator__user=self.request.user)

    def perform_create(self, serializer):
        profile = CreatorProfile.objects.filter(user=self.request.user).first()
        if not profile:
            raise ValidationError({'detail': 'Create a Creator Profile first.'})
        serializer.save(creator=profile)


class CreatorEarningsSummaryAPIView(APIView):
    """GET /api/payouts/earnings/ - Earnings & payout history summary for authenticated creator."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        profile = CreatorProfile.objects.filter(user=request.user).first()
        if not profile:
            return Response({'total_paid': '0.00', 'pending_payouts': '0.00', 'gross_completed': '0.00', 'payouts': []})
        payouts = PayoutRecord.objects.filter(creator=profile).select_related('campaign_payment__collaboration__campaign')
        from decimal import Decimal
        paid = Decimal(str(payouts.filter(status='paid').aggregate(s=Sum('amount'))['s'] or 0)).quantize(Decimal('0.01'))
        pending = Decimal(str(payouts.filter(status__in=('pending', 'processing')).aggregate(s=Sum('amount'))['s'] or 0)).quantize(Decimal('0.01'))
        gross = Decimal(str(CampaignPayment.objects.filter(
            collaboration__creator=profile,
            status__in=('captured', 'released'),
        ).aggregate(s=Sum('creator_net_amount'))['s'] or 0)).quantize(Decimal('0.01'))
        return Response({
            'total_paid': f'{paid:.2f}',
            'pending_payouts': f'{pending:.2f}',
            'net_earnings_eligible': f'{gross:.2f}',
            'payouts': PayoutRecordSerializer(payouts, many=True).data,
        })
