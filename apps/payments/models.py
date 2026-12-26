"""
apps/payments/models.py

Milestone-based campaign payment tracking, 10% platform commission snapshots,
GST-ready invoice metadata, and refund records.
IMPORTANT: Never stores card details, CVV, or UPI PINs.
This tracks milestone payments with authorized gateway IDs — it is NOT a regulated escrow wallet.
"""

import io
import uuid
from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


class CampaignPayment(models.Model):
    """Financial record for a campaign milestone payment funded by a Business."""

    STATUS_CHOICES = [
        ('created', 'Order Created'),
        ('captured', 'Captured (Milestone Active)'),
        ('released', 'Released for Creator Payout'),
        ('refunded', 'Refunded'),
        ('failed', 'Failed'),
    ]

    id = models.BigAutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    collaboration = models.ForeignKey(
        'collaborations.CollaborationRequest',
        on_delete=models.PROTECT,
        related_name='campaign_payments',
    )
    payer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='campaign_payments_made')
    invoice_number = models.CharField(max_length=60, unique=True)

    # Financial breakdown (snapshotted at creation time)
    gross_amount = models.DecimalField(max_digits=12, decimal_places=2)
    commission_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('10.00'))
    commission_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    gst_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('18.00'), help_text='GST rate applied on platform commission (subject to CA confirmation)')
    gst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    gateway_fee = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    creator_net_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    currency = models.CharField(max_length=10, default='INR')

    # Gateway references only (NO sensitive card/UPI credentials)
    razorpay_order_id = models.CharField(max_length=100, unique=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True)
    razorpay_signature = models.CharField(max_length=255, blank=True)
    buyer_gstin = models.CharField(max_length=20, blank=True)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='created')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'campaign_payments'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['razorpay_order_id']),
            models.Index(fields=['invoice_number']),
        ]

    @classmethod
    def generate_invoice_number(cls):
        now = timezone.now()
        prefix = f"QXCMP-{now.strftime('%Y%m')}"
        latest = cls.objects.filter(invoice_number__startswith=prefix).order_by('-invoice_number').first()
        seq = int(latest.invoice_number.split('-')[-1]) + 1 if latest else 1
        return f"{prefix}-{seq:04d}"

    def generate_invoice_pdf(self):
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle('CmpInv', parent=styles['Heading1'], fontSize=18, textColor=colors.HexColor('#1e293b'))
        elements = [
            Paragraph('<b>QRouteX Campaign Payment Invoice (GST-Ready Draft)</b>', title_style),
            Spacer(1, 12),
            Paragraph(
                f'<b>Invoice #:</b> {self.invoice_number}<br/>'
                f'<b>Campaign:</b> {self.collaboration.campaign.title}<br/>'
                f'<b>Creator:</b> {self.collaboration.creator.display_name}<br/>'
                f'<b>Status:</b> {self.get_status_display()}<br/>'
                f'<b>Buyer GSTIN:</b> {self.buyer_gstin or "N/A"}',
                styles['Normal'],
            ),
            Spacer(1, 16),
        ]
        table = Table([
            ['Component', 'Amount (INR)'],
            ['Gross Campaign Amount', f'₹{self.gross_amount:,.2f}'],
            [f'QRouteX Commission ({self.commission_percent}%)', f'₹{self.commission_amount:,.2f}'],
            [f'GST on Commission ({self.gst_percent}%)*', f'₹{self.gst_amount:,.2f}'],
            ['Creator Net Payout', f'₹{self.creator_net_amount:,.2f}'],
        ], colWidths=[320, 180])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4f46e5')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
            ('PADDING', (0, 0), (-1, -1), 8),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 16))
        elements.append(Paragraph('<font size="8" color="#64748b">*Verify GST/TDS applicability with a Chartered Accountant before live commercial invoicing. Milestone tracking is not a regulated escrow service.</font>', styles['Normal']))
        doc.build(elements)
        buf.seek(0)
        return buf


class RefundRecord(models.Model):
    """Tracks full or partial refunds on campaign payments."""

    STATUS_CHOICES = [
        ('requested', 'Requested'),
        ('processing', 'Processing'),
        ('processed', 'Processed'),
        ('failed', 'Failed'),
    ]

    id = models.BigAutoField(primary_key=True)
    campaign_payment = models.ForeignKey(CampaignPayment, on_delete=models.CASCADE, related_name='refunds')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reason = models.TextField()
    razorpay_refund_id = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='requested')
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'campaign_refunds'
        ordering = ['-created_at']


class WebhookEventLog(models.Model):
    """Idempotency and audit log for incoming Razorpay webhook events."""

    id = models.BigAutoField(primary_key=True)
    event_type = models.CharField(max_length=80)
    event_id = models.CharField(max_length=120, blank=True)
    signature_valid = models.BooleanField(default=False)
    payload_json = models.JSONField(default=dict)
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'payment_webhook_logs'
        ordering = ['-received_at']
