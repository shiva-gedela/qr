from django.urls import path
from . import api_views

urlpatterns = [
    path('campaign/', api_views.MyCampaignPaymentsListAPIView.as_view(), name='api_campaign_payments_list'),
    path('campaign/create-order/', api_views.CreateCampaignOrderAPIView.as_view(), name='api_campaign_create_order'),
    path('campaign/verify/', api_views.VerifyCampaignPaymentAPIView.as_view(), name='api_campaign_verify_payment'),
    path('campaign/invoice/<str:invoice_number>.pdf', api_views.CampaignInvoicePDFAPIView.as_view(), name='api_campaign_invoice_pdf'),
    path('webhooks/razorpay/', api_views.razorpay_webhook_view, name='api_razorpay_webhook'),
]
