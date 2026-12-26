from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, serializers
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.collaborations.models import CollaborationRequest
from .models import Review


class ReviewSerializer(serializers.ModelSerializer):
    reviewer_name = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = [
            'id', 'collaboration', 'reviewer', 'reviewer_name', 'reviewee',
            'reviewer_role', 'rating', 'comment', 'is_visible', 'created_at',
        ]
        read_only_fields = ['id', 'reviewer', 'reviewee', 'reviewer_role', 'is_visible', 'created_at']

    def get_reviewer_name(self, obj):
        return obj.reviewer.get_full_name()


class ReviewListCreateAPIView(generics.ListCreateAPIView):
    """GET/POST /api/reviews/ - Verified post-campaign reviews only."""

    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Review.objects.filter(is_visible=True).filter(
            Q(reviewer=self.request.user) | Q(reviewee=self.request.user)
        )

    def perform_create(self, serializer):
        collab = get_object_or_404(
            CollaborationRequest.objects.select_related('campaign__business', 'creator'),
            pk=serializer.validated_data['collaboration'].pk,
        )
        if collab.status not in ('approved', 'completed'):
            raise ValidationError({'detail': 'Reviews can only be submitted after deliverables are approved or completed.'})
        user = self.request.user
        if collab.campaign.business.owner == user:
            role = 'business'
            reviewee = collab.creator.user
        elif collab.creator.user == user:
            role = 'creator'
            reviewee = collab.campaign.business.owner
        else:
            raise PermissionDenied('Only collaboration participants can submit a review.')
        if Review.objects.filter(collaboration=collab, reviewer=user).exists():
            raise ValidationError({'detail': 'You have already reviewed this collaboration.'})
        serializer.save(reviewer=user, reviewee=reviewee, reviewer_role=role)
