"""
apps/payouts/models.py

Stores ONLY gateway payout reference IDs (never raw UPI PINs, CVVs, or card numbers).
Tracks creator payout records released after milestone approval.
"""

from django.conf import settings
from django.db import models


class CreatorPayoutAccount(models.Model):
    """Reference to an authorized payout destination (e.g. RazorpayX Contact/Fund Account ID)."""

    METHOD_CHOICES = [
        ('upi', 'UPI (Reference Only)'),
        ('bank_transfer', 'Bank Transfer (Reference Only)'),
    ]

    id = models.BigAutoField(primary_key=True)
    creator = models.ForeignKey('creators.CreatorProfile', on_delete=models.CASCADE, related_name='payout_accounts')
    method = models.CharField(max_length=20, choices=METHOD_CHOICES, default='upi')
    account_label = models.CharField(max_length=120, help_text='Display label e.g. HDFC •••• 1234 or user@upi')
    razorpay_contact_id = models.CharField(max_length=100, blank=True)
    razorpay_fund_account_id = models.CharField(max_length=100, blank=True)
    is_default = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'creator_payout_accounts'


class PayoutRecord(models.Model):
    """Tracks payout release for an approved/completed CampaignPayment."""

    STATUS_CHOICES = [
        ('pending', 'Pending Release'),
        ('processing', 'Processing'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
    ]

    id = models.BigAutoField(primary_key=True)
    creator = models.ForeignKey('creators.CreatorProfile', on_delete=models.PROTECT, related_name='payouts')
    campaign_payment = models.ForeignKey('payments.CampaignPayment', on_delete=models.PROTECT, related_name='payout_records')
    payout_account = models.ForeignKey(CreatorPayoutAccount, on_delete=models.SET_NULL, null=True, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    razorpay_payout_id = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'creator_payouts'
        ordering = ['-created_at']
