import json
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from rest_framework import generics, permissions, serializers, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.collaborations.models import CollaborationRequest
from .models import CampaignPayment, WebhookEventLog
from .services import (
    create_campaign_payment_order,
    verify_campaign_payment,
    verify_webhook_signature,
)


class CampaignPaymentSerializer(serializers.ModelSerializer):
    campaign_title = serializers.CharField(source='collaboration.campaign.title', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = CampaignPayment
        fields = [
            'id', 'uuid', 'invoice_number', 'collaboration', 'campaign_title',
            'gross_amount', 'commission_percent', 'commission_amount',
            'gst_percent', 'gst_amount', 'gateway_fee', 'creator_net_amount',
            'currency', 'razorpay_order_id', 'razorpay_payment_id',
            'buyer_gstin', 'status', 'status_display', 'created_at',
        ]
        read_only_fields = fields


class CreateCampaignOrderAPIView(APIView):
    """POST /api/payments/campaign/create-order/"""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        collab_id = request.data.get('collaboration_id')
        collab = get_object_or_404(CollaborationRequest.objects.select_related('campaign__business'), pk=collab_id)
        if collab.campaign.business.owner != request.user:
            raise PermissionDenied('Only the campaign business owner can fund this collaboration.')
        if collab.status not in ('accepted',):
            return Response({'error': f'Collaboration must be accepted before payment (current: {collab.status}).'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            payment = create_campaign_payment_order(request.user, collab)
        except RuntimeError as exc:
            return Response({'error': str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(CampaignPaymentSerializer(payment).data, status=status.HTTP_201_CREATED)


class VerifyCampaignPaymentAPIView(APIView):
    """POST /api/payments/campaign/verify/"""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        ok, msg, payment = verify_campaign_payment(
            payer=request.user,
            order_id=request.data.get('razorpay_order_id', ''),
            payment_id=request.data.get('razorpay_payment_id', ''),
            signature=request.data.get('razorpay_signature', ''),
            ip_address=request.META.get('REMOTE_ADDR', ''),
        )
        if not ok:
            return Response({'success': False, 'error': msg}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'success': True, 'message': msg, 'payment': CampaignPaymentSerializer(payment).data})


class MyCampaignPaymentsListAPIView(generics.ListAPIView):
    serializer_class = CampaignPaymentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CampaignPayment.objects.filter(payer=self.request.user).select_related('collaboration__campaign')


class CampaignInvoicePDFAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, invoice_number):
        payment = get_object_or_404(CampaignPayment, invoice_number=invoice_number)
        is_payer = payment.payer == request.user
        is_creator = payment.collaboration.creator.user == request.user
        if not (is_payer or is_creator or request.user.is_staff):
            raise PermissionDenied('Not authorized to download this invoice.')
        pdf = payment.generate_invoice_pdf()
        resp = HttpResponse(pdf.getvalue(), content_type='application/pdf')
        resp['Content-Disposition'] = f'attachment; filename="{payment.invoice_number}.pdf"'
        return resp


@csrf_exempt
def razorpay_webhook_view(request):
    """POST /api/payments/webhooks/razorpay/ - Strictly verifies X-Razorpay-Signature."""
    if request.method != 'POST':
        return HttpResponse(status=405)
    raw = request.body
    sig = request.headers.get('X-Razorpay-Signature', '')
    valid = verify_webhook_signature(raw, sig)
    try:
        payload = json.loads(raw.decode('utf-8') or '{}')
    except json.JSONDecodeError:
        payload = {}

    WebhookEventLog.objects.create(
        event_type=str(payload.get('event', 'unknown'))[:80],
        event_id=str(request.headers.get('X-Razorpay-Event-Id', ''))[:120],
        signature_valid=valid,
        payload_json=payload if valid else {},
    )
    if not valid:
        return HttpResponse(json.dumps({'error': 'Invalid webhook signature.'}), status=400, content_type='application/json')
    return HttpResponse(json.dumps({'status': 'ok'}), status=200, content_type='application/json')
