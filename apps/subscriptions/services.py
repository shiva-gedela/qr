"""
apps/subscriptions/services.py

Razorpay order creation, payment signature verification, subscription provisioning,
and default tier seeding.
"""

import hmac
import hashlib
import logging
import uuid
from decimal import Decimal
from datetime import timedelta
from django.conf import settings
from django.utils import timezone
from django.contrib.auth import get_user_model

from .models import SubscriptionPlan, Subscription, Payment, AuditLog

logger = logging.getLogger('apps')
User = get_user_model()


def get_razorpay_client():
    """Returns initialized Razorpay Client or None if library not loaded."""
    key_id = getattr(settings, 'RAZORPAY_KEY_ID', '')
    key_secret = getattr(settings, 'RAZORPAY_KEY_SECRET', '')
    if key_id and key_secret:
        try:
            import razorpay
            return razorpay.Client(auth=(key_id, key_secret))
        except Exception:
            logger.exception('Failed to initialize Razorpay client')
            return None
    return None


def seed_default_plans():
    """Ensure the 4 legacy Event/QR plans and 6 new Marketplace plans exist in the database."""
    default_plans = [
        # ── Legacy Event & QR Plans (Preserved) ──────────────────────────────
        {
            'code': 'free',
            'audience': 'event',
            'billing_cycle': 'lifetime',
            'name': 'Free Forever',
            'badge': 'FREE',
            'price': Decimal('0.00'),
            'annual_price': None,
            'duration_days': 0,
            'max_events': 1,
            'max_storage_mb': 50,
            'custom_qr_allowed': False,
            'guest_upload_allowed': False,
            'business_profile_allowed': False,
            'tabletop_standee_pdf': False,
            'remove_branding': False,
            'features_json': ['1 event invitation', 'Standard QR code', '50MB photo storage'],
            'limits_json': {'max_events': 1, 'max_storage_mb': 50},
            'order': 1,
            'description': 'Essential event invitation with standard QR code and 50MB photo storage.',
        },
        {
            'code': 'premium_event',
            'audience': 'event',
            'billing_cycle': 'yearly',
            'name': 'Premium Event Plan',
            'badge': 'POPULAR',
            'price': Decimal('999.00'),
            'annual_price': Decimal('999.00'),
            'duration_days': 365,
            'max_events': 5,
            'max_storage_mb': 1024,
            'custom_qr_allowed': True,
            'guest_upload_allowed': True,
            'business_profile_allowed': False,
            'tabletop_standee_pdf': True,
            'remove_branding': True,
            'features_json': ['5 events', 'Custom QR colors & logo', '1GB media gallery', 'Printable PDF cards'],
            'limits_json': {'max_events': 5, 'max_storage_mb': 1024},
            'order': 2,
            'description': 'Full event mini-website with custom QR colors & logo, 1GB media gallery, and printable PDF cards.',
        },
        {
            'code': 'wedding_package',
            'audience': 'event',
            'billing_cycle': 'yearly',
            'name': 'Wedding Package',
            'badge': 'BEST VALUE',
            'price': Decimal('2499.00'),
            'annual_price': Decimal('2499.00'),
            'duration_days': 365,
            'max_events': 3,
            'max_storage_mb': 5120,
            'custom_qr_allowed': True,
            'guest_upload_allowed': True,
            'business_profile_allowed': True,
            'tabletop_standee_pdf': True,
            'remove_branding': True,
            'features_json': ['5GB storage', 'Guest upload moderation queue', 'Countdown timer', 'Printable standees'],
            'limits_json': {'max_events': 3, 'max_storage_mb': 5120},
            'order': 3,
            'description': 'The ultimate grand wedding experience with 5GB storage, live guest photo sharing with moderation queue, countdown timer, and printable standees.',
        },
        {
            'code': 'business_annual',
            'audience': 'event',
            'billing_cycle': 'yearly',
            'name': 'Business Annual Subscription',
            'badge': 'FOR BUSINESS',
            'price': Decimal('4999.00'),
            'annual_price': Decimal('4999.00'),
            'duration_days': 365,
            'max_events': 10,
            'max_storage_mb': 2048,
            'custom_qr_allowed': True,
            'guest_upload_allowed': True,
            'business_profile_allowed': True,
            'tabletop_standee_pdf': True,
            'remove_branding': True,
            'features_json': ['Digital business profile', 'Products & services catalog', 'vCard 3.0 saving', 'Standee PDF generator'],
            'limits_json': {'max_events': 10, 'max_storage_mb': 2048},
            'order': 4,
            'description': 'Complete digital business profile, unlimited products/services catalog, vCard 3.0 phonebook saving, and tabletop standee PDF generator.',
        },
        # ── Creator / Influencer Marketplace Plans ───────────────────────────
        {
            'code': 'creator_basic',
            'audience': 'creator',
            'billing_cycle': 'monthly',
            'name': 'Basic',
            'badge': 'STARTER',
            'price': Decimal('199.00'),
            'annual_price': Decimal('1990.00'),
            'duration_days': 30,
            'commission_percent': Decimal('10.00'),
            'max_events': 1,
            'max_storage_mb': 200,
            'custom_qr_allowed': True,
            'business_profile_allowed': False,
            'features_json': [
                'Creator profile & public page',
                'Portfolio showcase (up to 6 items)',
                'Limited business discovery',
                'Up to 5 collaboration requests / month',
            ],
            'limits_json': {'max_portfolio_items': 6, 'max_collab_requests_per_month': 5, 'visibility_tier': 1},
            'order': 1,
            'description': 'Creator profile, portfolio showcase, limited business discovery, and basic collaboration requests.',
        },
        {
            'code': 'creator_pro',
            'audience': 'creator',
            'billing_cycle': 'monthly',
            'name': 'Pro',
            'badge': 'POPULAR',
            'price': Decimal('399.00'),
            'annual_price': Decimal('3990.00'),
            'duration_days': 30,
            'commission_percent': Decimal('10.00'),
            'max_events': 3,
            'max_storage_mb': 1024,
            'custom_qr_allowed': True,
            'business_profile_allowed': False,
            'features_json': [
                'All Basic features',
                'Enhanced creator visibility in search',
                'Advanced analytics where available',
                'Up to 25 collaboration requests / month',
                'Portfolio highlights',
            ],
            'limits_json': {'max_portfolio_items': 20, 'max_collab_requests_per_month': 25, 'visibility_tier': 2, 'advanced_analytics': True},
            'order': 2,
            'description': 'All Basic features plus enhanced visibility, analytics where available, portfolio highlights, and more collaborations.',
        },
        {
            'code': 'creator_elite',
            'audience': 'creator',
            'billing_cycle': 'monthly',
            'name': 'Elite',
            'badge': 'BEST VALUE',
            'price': Decimal('799.00'),
            'annual_price': Decimal('7990.00'),
            'duration_days': 30,
            'commission_percent': Decimal('10.00'),
            'max_events': 10,
            'max_storage_mb': 3072,
            'custom_qr_allowed': True,
            'business_profile_allowed': False,
            'features_json': [
                'All Pro features',
                'Premium marketplace profile placement',
                'Advanced campaign insights',
                'Priority support',
                'Additional portfolio customization',
            ],
            'limits_json': {'max_portfolio_items': 50, 'max_collab_requests_per_month': 100, 'visibility_tier': 3, 'advanced_analytics': True, 'priority_support': True},
            'order': 3,
            'description': 'All Pro features plus premium profile placement, advanced campaign insights, priority support, and extended portfolio customization.',
        },
        # ── Business / Advertiser Marketplace Plans ──────────────────────────
        {
            'code': 'business_starter',
            'audience': 'business',
            'billing_cycle': 'monthly',
            'name': 'Starter',
            'badge': 'STARTER',
            'price': Decimal('499.00'),
            'annual_price': Decimal('4990.00'),
            'duration_days': 30,
            'commission_percent': Decimal('10.00'),
            'max_events': 2,
            'max_storage_mb': 500,
            'custom_qr_allowed': True,
            'business_profile_allowed': True,
            'features_json': [
                'Business profile & digital card',
                'Basic creator discovery',
                'Up to 1 active campaign',
                'Up to 5 collaboration requests / month',
            ],
            'limits_json': {'max_active_campaigns': 1, 'max_collab_requests_per_month': 5, 'advanced_filters': False, 'visibility_tier': 1},
            'order': 1,
            'description': 'Business profile, basic creator discovery, and limited collaboration requests.',
        },
        {
            'code': 'business_growth',
            'audience': 'business',
            'billing_cycle': 'monthly',
            'name': 'Growth',
            'badge': 'POPULAR',
            'price': Decimal('999.00'),
            'annual_price': Decimal('9990.00'),
            'duration_days': 30,
            'commission_percent': Decimal('10.00'),
            'max_events': 5,
            'max_storage_mb': 2048,
            'custom_qr_allowed': True,
            'business_profile_allowed': True,
            'features_json': [
                'All Starter features',
                'Advanced creator search filters',
                'Up to 5 active campaigns',
                'Up to 25 collaboration requests / month',
                'Campaign analytics & lead management',
            ],
            'limits_json': {'max_active_campaigns': 5, 'max_collab_requests_per_month': 25, 'advanced_filters': True, 'lead_management': True, 'visibility_tier': 2},
            'order': 2,
            'description': 'All Starter features plus advanced creator filters, more campaign requests, campaign analytics, and lead management.',
        },
        {
            'code': 'business_pro',
            'audience': 'business',
            'billing_cycle': 'monthly',
            'name': 'Pro',
            'badge': 'ENTERPRISE',
            'price': Decimal('1999.00'),
            'annual_price': Decimal('19990.00'),
            'duration_days': 30,
            'commission_percent': Decimal('10.00'),
            'max_events': 15,
            'max_storage_mb': 5120,
            'custom_qr_allowed': True,
            'business_profile_allowed': True,
            'features_json': [
                'All Growth features',
                'Priority creator discovery',
                'Multiple campaigns (up to 25 active)',
                'Advanced reports & exports',
                'Premium business visibility',
                'Priority support',
            ],
            'limits_json': {'max_active_campaigns': 25, 'max_collab_requests_per_month': 150, 'advanced_filters': True, 'lead_management': True, 'priority_support': True, 'visibility_tier': 3},
            'order': 3,
            'description': 'All Growth features plus priority creator discovery, multiple campaigns, advanced reports, premium business visibility, and priority support.',
        },
    ]

    created_plans = []
    for p in default_plans:
        code = p.pop('code')
        obj, _ = SubscriptionPlan.objects.update_or_create(code=code, defaults=p)
        created_plans.append(obj)
    return created_plans


def create_razorpay_order(user, plan, billing_cycle=None):
    """
    Creates an order on Razorpay and initializes a Payment record.
    Supports real Razorpay client as well as guarded dev sandbox fallback.
    """
    cycle = billing_cycle if billing_cycle in ('monthly', 'yearly', 'lifetime') else plan.billing_cycle
    amount_decimal = plan.get_effective_price(cycle)
    amount_in_paise = int(amount_decimal * 100)
    allow_mock = getattr(settings, 'RAZORPAY_ALLOW_MOCK', False)

    client = get_razorpay_client()
    invoice_number = Payment.generate_invoice_number()

    razorpay_order_id = None
    if client and amount_in_paise > 0:
        try:
            order_data = {
                'amount': amount_in_paise,
                'currency': 'INR',
                'receipt': invoice_number,
                'notes': {
                    'user_id': str(user.pk),
                    'plan_code': plan.code,
                    'billing_cycle': cycle,
                    'invoice_number': invoice_number,
                }
            }
            order = client.order.create(data=order_data)
            razorpay_order_id = order['id']
        except Exception:
            logger.exception('Razorpay subscription order creation failed for user=%s plan=%s', user.pk, plan.code)
            razorpay_order_id = None

    if not razorpay_order_id:
        if not allow_mock:
            raise RuntimeError("Payment gateway is not configured. Cannot create live order.")
        razorpay_order_id = f"order_mock_{uuid.uuid4().hex[:14]}"

    payment = Payment.objects.create(
        user=user,
        plan=plan,
        invoice_number=invoice_number,
        amount=amount_decimal,
        currency='INR',
        razorpay_order_id=razorpay_order_id,
        status='created',
        notes=f"billing_cycle={cycle}",
    )

    return {
        'payment': payment,
        'order_id': razorpay_order_id,
        'amount': amount_in_paise,
        'amount_display': amount_decimal,
        'billing_cycle': cycle,
        'currency': 'INR',
        'key_id': getattr(settings, 'RAZORPAY_KEY_ID', 'rzp_test_placeholder_key'),
        'invoice_number': invoice_number,
        'plan_name': plan.name,
    }


def verify_and_activate_payment(user, razorpay_order_id, razorpay_payment_id, razorpay_signature, ip_address=''):
    """
    Verifies Razorpay payment signature strictly, captures transaction, and activates subscription.
    Mock order verification is only permitted when RAZORPAY_ALLOW_MOCK=True.
    """
    try:
        payment = Payment.objects.get(razorpay_order_id=razorpay_order_id, user=user)
    except Payment.DoesNotExist:
        return False, "Order not found.", None

    is_valid_sig = False
    allow_mock = getattr(settings, 'RAZORPAY_ALLOW_MOCK', False)
    key_secret = getattr(settings, 'RAZORPAY_KEY_SECRET', '')

    if razorpay_order_id.startswith('order_mock_') and allow_mock:
        is_valid_sig = True
    elif key_secret and razorpay_payment_id and razorpay_signature:
        try:
            payload = f"{razorpay_order_id}|{razorpay_payment_id}".encode('utf-8')
            generated_sig = hmac.new(
                key_secret.encode('utf-8'),
                payload,
                hashlib.sha256,
            ).hexdigest()
            is_valid_sig = hmac.compare_digest(generated_sig, razorpay_signature)
        except Exception:
            logger.exception('Razorpay signature HMAC verification error for order=%s', razorpay_order_id)
            is_valid_sig = False
    else:
        is_valid_sig = False

    if not is_valid_sig:
        payment.status = 'failed'
        payment.save(update_fields=['status', 'updated_at'])
        AuditLog.objects.create(
            user=user,
            action='PAYMENT_FAILED',
            resource_type='Payment',
            resource_id=str(payment.pk),
            ip_address=ip_address,
            details=f"Signature verification failed for order {razorpay_order_id}"
        )
        return False, "Payment signature verification failed.", payment

    # Determine billing cycle recorded during order creation
    cycle = payment.plan.billing_cycle
    if payment.notes and 'billing_cycle=' in payment.notes:
        parsed_cycle = payment.notes.split('billing_cycle=')[-1].split()[0].strip()
        if parsed_cycle in ('monthly', 'yearly', 'lifetime'):
            cycle = parsed_cycle

    payment.razorpay_payment_id = razorpay_payment_id
    payment.razorpay_signature = razorpay_signature
    payment.status = 'captured'
    payment.save(update_fields=['razorpay_payment_id', 'razorpay_signature', 'status', 'updated_at'])

    # Calculate Subscription duration
    now = timezone.now()
    duration_days = payment.plan.get_duration_for_cycle(cycle)
    end_date = (now + timedelta(days=duration_days)) if duration_days > 0 else None

    # Expire previous active subscriptions in the same audience (so Creator & Business/Event plans can coexist)
    Subscription.objects.filter(
        user=user,
        status='active',
        plan__audience=payment.plan.audience,
    ).update(status='expired')

    subscription = Subscription.objects.create(
        user=user,
        plan=payment.plan,
        billing_cycle=cycle,
        status='active',
        start_date=now,
        end_date=end_date,
    )

    payment.subscription = subscription
    payment.save(update_fields=['subscription', 'updated_at'])

    user.is_premium = True
    user.save(update_fields=['is_premium'])

    AuditLog.objects.create(
        user=user,
        action='PAYMENT_SUCCESS',
        resource_type='Payment',
        resource_id=str(payment.pk),
        ip_address=ip_address,
        details=f"Payment of ₹{payment.amount} captured for plan {payment.plan.name} ({cycle}) (Invoice: {payment.invoice_number})"
    )

    return True, "Payment successful and plan activated!", payment

