import hashlib
import hmac
import logging
import uuid
from decimal import Decimal, ROUND_HALF_UP
from django.conf import settings

from apps.subscriptions.models import AuditLog
from apps.subscriptions.services import get_razorpay_client
from .models import CampaignPayment

logger = logging.getLogger('apps')


def calculate_commission_breakdown(gross_amount, commission_percent=None, gst_percent=Decimal('18.00')):
    """Calculate platform commission, GST on commission, and creator net payout."""
    gross = Decimal(str(gross_amount)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    pct = Decimal(str(commission_percent if commission_percent is not None else getattr(settings, 'PLATFORM_COMMISSION_PERCENT', 10)))
    commission = (gross * pct / Decimal('100')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    gst = (commission * Decimal(str(gst_percent)) / Decimal('100')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    creator_net = (gross - commission).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return {
        'gross_amount': gross,
        'commission_percent': pct,
        'commission_amount': commission,
        'gst_percent': Decimal(str(gst_percent)),
        'gst_amount': gst,
        'creator_net_amount': creator_net,
    }


def create_campaign_payment_order(payer, collaboration):
    gross = collaboration.agreed_price or collaboration.proposed_price
    breakdown = calculate_commission_breakdown(gross)
    invoice_number = CampaignPayment.generate_invoice_number()
    amount_paise = int(breakdown['gross_amount'] * 100)
    allow_mock = getattr(settings, 'RAZORPAY_ALLOW_MOCK', False)

    client = get_razorpay_client()
    order_id = None
    if client and amount_paise > 0:
        try:
            order = client.order.create(data={
                'amount': amount_paise,
                'currency': 'INR',
                'receipt': invoice_number,
                'notes': {'collaboration_id': str(collaboration.pk), 'invoice_number': invoice_number},
            })
            order_id = order['id']
        except Exception:
            logger.exception('Razorpay campaign order creation failed for collaboration=%s', collaboration.pk)
            order_id = None

    if not order_id:
        if not allow_mock:
            raise RuntimeError('Razorpay gateway is not configured for live campaign orders.')
        order_id = f'order_mock_cmp_{uuid.uuid4().hex[:12]}'

    payment = CampaignPayment.objects.create(
        collaboration=collaboration,
        payer=payer,
        invoice_number=invoice_number,
        buyer_gstin=collaboration.campaign.business.gst_number,
        razorpay_order_id=order_id,
        status='created',
        **breakdown,
    )
    return payment


def verify_campaign_payment(payer, order_id, payment_id, signature, ip_address=''):
    try:
        payment = CampaignPayment.objects.select_related('collaboration').get(razorpay_order_id=order_id, payer=payer)
    except CampaignPayment.DoesNotExist:
        return False, 'Campaign payment order not found.', None

    allow_mock = getattr(settings, 'RAZORPAY_ALLOW_MOCK', False)
    key_secret = getattr(settings, 'RAZORPAY_KEY_SECRET', '')
    valid = False
    if order_id.startswith('order_mock_') and allow_mock:
        valid = True
    elif key_secret and payment_id and signature:
        expected = hmac.new(
            key_secret.encode('utf-8'),
            f'{order_id}|{payment_id}'.encode('utf-8'),
            hashlib.sha256,
        ).hexdigest()
        valid = hmac.compare_digest(expected, signature)

    if not valid:
        payment.status = 'failed'
        payment.save(update_fields=['status', 'updated_at'])
        AuditLog.objects.create(
            user=payer, action='PAYMENT_FAILED', resource_type='CampaignPayment',
            resource_id=str(payment.pk), ip_address=ip_address,
            details=f'Signature failed for campaign order {order_id}',
        )
        return False, 'Signature verification failed.', payment

    payment.razorpay_payment_id = payment_id
    payment.razorpay_signature = signature
    payment.status = 'captured'
    payment.save(update_fields=['razorpay_payment_id', 'razorpay_signature', 'status', 'updated_at'])

    collab = payment.collaboration
    collab.status = 'funded'
    collab.save(update_fields=['status', 'updated_at'])

    AuditLog.objects.create(
        user=payer, action='PAYMENT_SUCCESS', resource_type='CampaignPayment',
        resource_id=str(payment.pk), ip_address=ip_address,
        details=f'Captured ₹{payment.gross_amount} (Commission ₹{payment.commission_amount}, Net ₹{payment.creator_net_amount})',
    )
    return True, 'Campaign payment verified and milestone activated.', payment


def verify_webhook_signature(raw_body: bytes, signature_header: str) -> bool:
    secret = getattr(settings, 'RAZORPAY_WEBHOOK_SECRET', '')
    if not secret or not signature_header:
        return False
    expected = hmac.new(secret.encode('utf-8'), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header)
