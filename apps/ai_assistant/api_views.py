from django.shortcuts import get_object_or_404
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.creators.models import CreatorProfile
from .services import (
    evaluate_engagement_risk,
    generate_campaign_brief,
    recommend_creators,
    suggest_budget,
)


class AICreatorMatchAPIView(APIView):
    """POST /api/ai/match-creators/"""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        city = str(request.data.get('city', 'Hyderabad'))
        cat = str(request.data.get('category', ''))
        max_budget = request.data.get('max_budget')
        return Response({'recommendations': recommend_creators(city=city, category_slug=cat, max_budget=max_budget)})


class AICampaignBriefAPIView(APIView):
    """POST /api/ai/campaign-brief/"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        return Response(generate_campaign_brief(
            business_name=str(request.data.get('business_name', 'Your Brand')),
            category=str(request.data.get('category', 'Lifestyle')),
            city=str(request.data.get('city', 'Hyderabad')),
            platform=str(request.data.get('platform', 'instagram')),
            goal=str(request.data.get('goal', 'Brand Awareness')),
        ))


class AIBudgetSuggestAPIView(APIView):
    """POST /api/ai/budget-suggest/"""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        return Response(suggest_budget(
            platform=str(request.data.get('platform', 'instagram')),
            followers=request.data.get('followers', 25000),
        ))


class AIEngagementRiskAPIView(APIView):
    """GET /api/ai/engagement-risk/<creator_id>/"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, creator_id):
        creator = get_object_or_404(CreatorProfile.objects.prefetch_related('social_accounts'), pk=creator_id)
        return Response(evaluate_engagement_risk(creator))
