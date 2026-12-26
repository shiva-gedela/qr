from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.subscriptions.models import AuditLog
from apps.subscriptions.serializers import SubscriptionSerializer
from .models import CreatorCategory, CreatorProfile, CreatorRateCard, CreatorPortfolioItem
from .serializers import (
    CreatorCategorySerializer,
    CreatorProfilePublicSerializer,
    CreatorProfileWriteSerializer,
    CreatorRateCardSerializer,
    CreatorPortfolioItemSerializer,
)
from .services import seed_creator_categories, get_active_creator_subscription, get_creator_limits


class CreatorCategoryListAPIView(generics.ListAPIView):
    """GET /api/creators/categories/ - Public list of creator categories."""

    serializer_class = CreatorCategorySerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None

    def get_queryset(self):
        qs = CreatorCategory.objects.filter(is_active=True).order_by('order', 'name')
        if not qs.exists():
            seed_creator_categories()
            qs = CreatorCategory.objects.filter(is_active=True).order_by('order', 'name')
        return qs


class CreatorPublicListAPIView(generics.ListAPIView):
    """GET /api/creators/ - Public list of active creators with basic filters."""

    serializer_class = CreatorProfilePublicSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = (
            CreatorProfile.objects.filter(is_active=True)
            .prefetch_related('categories', 'social_accounts', 'rate_cards', 'portfolio_items')
            .distinct()
        )
        q = self.request.query_params.get('q', '').strip()
        city = self.request.query_params.get('city', '').strip()
        category = self.request.query_params.get('category', '').strip()
        platform = self.request.query_params.get('platform', '').strip()
        verified = self.request.query_params.get('verified', '').strip().lower()

        if q:
            qs = qs.filter(Q(display_name__icontains=q) | Q(tagline__icontains=q) | Q(bio__icontains=q))
        if city:
            qs = qs.filter(city__icontains=city)
        if category:
            qs = qs.filter(categories__slug=category)
        if platform:
            qs = qs.filter(social_accounts__platform=platform)
        if verified in ('true', '1', 'yes'):
            qs = qs.filter(verification_status='verified')
        return qs


class CreatorPublicDetailAPIView(generics.RetrieveAPIView):
    """GET /api/creators/<slug>/ - Public creator profile details."""

    serializer_class = CreatorProfilePublicSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = 'slug'

    def get_queryset(self):
        return (
            CreatorProfile.objects.filter(is_active=True)
            .prefetch_related('categories', 'social_accounts', 'rate_cards', 'portfolio_items')
        )


class MyCreatorProfileAPIView(APIView):
    """GET/POST/PATCH /api/creators/me/ - Manage authenticated user's CreatorProfile."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        profile = CreatorProfile.objects.filter(user=request.user).prefetch_related(
            'categories', 'social_accounts', 'rate_cards', 'portfolio_items'
        ).first()
        if not profile:
            return Response({'exists': False, 'profile': None}, status=status.HTTP_200_OK)
        return Response({'exists': True, 'profile': CreatorProfilePublicSerializer(profile).data})

    def post(self, request):
        existing = CreatorProfile.objects.filter(user=request.user).first()
        if existing:
            serializer = CreatorProfileWriteSerializer(existing, data=request.data, partial=True)
            status_code = status.HTTP_200_OK
        else:
            serializer = CreatorProfileWriteSerializer(data=request.data)
            status_code = status.HTTP_201_CREATED

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        profile = serializer.save(user=request.user)
        user = request.user
        if not user.is_creator:
            user.is_creator = True
            if user.primary_role == 'general':
                user.primary_role = 'creator'
            user.save(update_fields=['is_creator', 'primary_role', 'updated_at'])

        return Response(CreatorProfilePublicSerializer(profile).data, status=status_code)

    def patch(self, request):
        profile = get_object_or_404(CreatorProfile, user=request.user)
        serializer = CreatorProfileWriteSerializer(profile, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        profile = serializer.save()
        return Response(CreatorProfilePublicSerializer(profile).data)


class MyCreatorDashboardAPIView(APIView):
    """GET /api/creators/me/dashboard/ - Aggregated Creator Dashboard payload for Web & Flutter."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        profile = (
            CreatorProfile.objects.filter(user=request.user)
            .prefetch_related('categories', 'social_accounts', 'rate_cards', 'portfolio_items')
            .first()
        )
        sub = get_active_creator_subscription(request.user)
        limits = get_creator_limits(request.user)
        return Response({
            'has_profile': profile is not None,
            'profile': CreatorProfilePublicSerializer(profile).data if profile else None,
            'subscription': SubscriptionSerializer(sub).data if sub else None,
            'limits': limits,
            'stats': {
                'social_accounts_count': profile.social_accounts.count() if profile else 0,
                'rate_cards_count': profile.rate_cards.filter(is_active=True).count() if profile else 0,
                'portfolio_count': profile.portfolio_items.count() if profile else 0,
                'total_reported_followers': profile.total_reported_followers if profile else 0,
                'rating_avg': str(profile.rating_avg) if profile else '0.00',
                'review_count': profile.review_count if profile else 0,
                'completed_campaigns_count': profile.completed_campaigns_count if profile else 0,
            },
        })


class MyCreatorVerificationRequestAPIView(APIView):
    """POST /api/creators/me/request-verification/ - Request admin verification review."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        profile = get_object_or_404(CreatorProfile, user=request.user)
        if profile.verification_status == 'verified':
            return Response({'message': 'Profile is already verified.', 'verification_status': 'verified'})
        profile.verification_status = 'pending'
        profile.save(update_fields=['verification_status', 'updated_at'])
        AuditLog.objects.create(
            user=request.user,
            action='ROLE_UPDATED',
            resource_type='CreatorProfile',
            resource_id=str(profile.pk),
            ip_address=request.META.get('REMOTE_ADDR', ''),
            details=f'Creator {profile.display_name} requested profile verification.',
        )
        return Response({'message': 'Verification request submitted for admin review.', 'verification_status': 'pending'})


class MyRateCardListCreateAPIView(generics.ListCreateAPIView):
    """GET/POST /api/creators/me/rate-cards/"""

    serializer_class = CreatorRateCardSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CreatorRateCard.objects.filter(creator__user=self.request.user)

    def perform_create(self, serializer):
        profile = CreatorProfile.objects.filter(user=self.request.user).first()
        if not profile:
            raise ValidationError({'detail': 'Create a Creator Profile first.'})
        serializer.save(creator=profile)


class MyRateCardDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /api/creators/me/rate-cards/<pk>/"""

    serializer_class = CreatorRateCardSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CreatorRateCard.objects.filter(creator__user=self.request.user)


class MyPortfolioListCreateAPIView(generics.ListCreateAPIView):
    """GET/POST /api/creators/me/portfolio/"""

    serializer_class = CreatorPortfolioItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CreatorPortfolioItem.objects.filter(creator__user=self.request.user)

    def perform_create(self, serializer):
        profile = CreatorProfile.objects.filter(user=self.request.user).first()
        if not profile:
            raise ValidationError({'detail': 'Create a Creator Profile first.'})
        limits = get_creator_limits(self.request.user)
        max_items = limits.get('max_portfolio_items', 3)
        if profile.portfolio_items.count() >= max_items:
            raise ValidationError({
                'detail': f'Your current plan allows up to {max_items} portfolio items. Upgrade your Creator plan to add more.'
            })
        serializer.save(creator=profile, is_manual_metric=True)


class MyPortfolioDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /api/creators/me/portfolio/<pk>/"""

    serializer_class = CreatorPortfolioItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CreatorPortfolioItem.objects.filter(creator__user=self.request.user)
