from django.urls import path
from . import api_views

urlpatterns = [
    path('match-creators/', api_views.AICreatorMatchAPIView.as_view(), name='api_ai_match_creators'),
    path('campaign-brief/', api_views.AICampaignBriefAPIView.as_view(), name='api_ai_campaign_brief'),
    path('budget-suggest/', api_views.AIBudgetSuggestAPIView.as_view(), name='api_ai_budget_suggest'),
    path('engagement-risk/<int:creator_id>/', api_views.AIEngagementRiskAPIView.as_view(), name='api_ai_engagement_risk'),
]
