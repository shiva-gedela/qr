from django.contrib import admin
from .models import CampaignPayment, RefundRecord, WebhookEventLog


@admin.register(CampaignPayment)
class CampaignPaymentAdmin(admin.ModelAdmin):
    list_display = ('invoice_number', 'collaboration', 'gross_amount', 'commission_amount', 'gst_amount', 'creator_net_amount', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('invoice_number', 'razorpay_order_id', 'razorpay_payment_id')
    readonly_fields = ('uuid', 'invoice_number', 'created_at', 'updated_at')


@admin.register(RefundRecord)
class RefundRecordAdmin(admin.ModelAdmin):
    list_display = ('campaign_payment', 'amount', 'status', 'processed_by', 'created_at')
    list_filter = ('status',)


@admin.register(WebhookEventLog)
class WebhookEventLogAdmin(admin.ModelAdmin):
    list_display = ('event_type', 'event_id', 'signature_valid', 'received_at')
    list_filter = ('signature_valid', 'event_type')
    readonly_fields = ('received_at',)
