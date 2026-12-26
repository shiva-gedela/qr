from django.urls import path
from . import api_views

urlpatterns = [
    path('accounts/', api_views.PayoutAccountListCreateAPIView.as_view(), name='api_payout_accounts'),
    path('earnings/', api_views.CreatorEarningsSummaryAPIView.as_view(), name='api_creator_earnings'),
]
