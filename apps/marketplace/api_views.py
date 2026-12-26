from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.creators.models import CreatorCategory, CreatorProfile
from apps.creators.serializers import CreatorCategorySerializer, CreatorProfilePublicSerializer
from apps.creators.services import seed_creator_categories
from .models import SavedCreator
from .services import search_creators


class SavedCreatorSerializer(serializers.ModelSerializer):
    creator = CreatorProfilePublicSerializer(read_only=True)

    class Meta:
        model = SavedCreator
        fields = ['id', 'creator', 'notes', 'created_at']


class MarketplaceCreatorSearchAPIView(generics.ListAPIView):
    """GET /api/marketplace/creators/ - Public search & filter endpoint for influencer discovery."""

    serializer_class = CreatorProfilePublicSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return search_creators(self.request.query_params)


class MarketplaceFeaturedAPIView(APIView):
    """GET /api/marketplace/featured/ - Featured creators & categories for home/app discovery."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        categories = CreatorCategory.objects.filter(is_active=True).order_by('order', 'name')
        if not categories.exists():
            seed_creator_categories()
            categories = CreatorCategory.objects.filter(is_active=True).order_by('order', 'name')
        featured = (
            CreatorProfile.objects.filter(is_active=True)
            .prefetch_related('categories', 'social_accounts', 'rate_cards')
            .order_by('-is_featured', '-verification_status', '-rating_avg', '-created_at')[:8]
        )
        return Response({
            'launch_city': 'Hyderabad, Telangana',
            'tagline': 'Scan. Navigate. Arrive. Connect. Grow.',
            'categories': CreatorCategorySerializer(categories, many=True).data,
            'featured_creators': CreatorProfilePublicSerializer(featured, many=True).data,
            'counts': {
                'active_creators': CreatorProfile.objects.filter(is_active=True).count(),
                'hyderabad_creators': CreatorProfile.objects.filter(is_active=True, city__icontains='Hyderabad').count(),
            },
        })


class SavedCreatorListAPIView(generics.ListAPIView):
    """GET /api/marketplace/saved/ - Authenticated user's shortlisted creators."""

    serializer_class = SavedCreatorSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return (
            SavedCreator.objects.filter(user=self.request.user)
            .select_related('creator')
            .prefetch_related('creator__categories', 'creator__social_accounts', 'creator__rate_cards')
        )


class ToggleSaveCreatorAPIView(APIView):
    """POST /api/marketplace/creators/<creator_id>/toggle-save/"""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, creator_id):
        creator = get_object_or_404(CreatorProfile, pk=creator_id, is_active=True)
        existing = SavedCreator.objects.filter(user=request.user, creator=creator).first()
        if existing:
            existing.delete()
            return Response({'saved': False, 'message': f'Removed {creator.display_name} from shortlist.'})
        notes = str(request.data.get('notes', '')).strip()[:250]
        SavedCreator.objects.create(user=request.user, creator=creator, notes=notes)
        return Response({'saved': True, 'message': f'Saved {creator.display_name} to shortlist.'}, status=status.HTTP_201_CREATED)
