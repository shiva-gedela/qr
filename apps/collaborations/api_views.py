from decimal import Decimal, InvalidOperation
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.campaigns.models import Campaign
from apps.creators.models import CreatorProfile
from .models import CollaborationRequest, DeliverableSubmission, Dispute
from .serializers import (
    CollaborationRequestSerializer,
    DeliverableSubmissionSerializer,
    DisputeSerializer,
)


def _get_participant_collab(user, pk):
    return get_object_or_404(
        CollaborationRequest.objects.select_related('campaign__business', 'creator'),
        Q(campaign__business__owner=user) | Q(creator__user=user),
        pk=pk,
    )


class CollaborationListCreateAPIView(generics.ListCreateAPIView):
    """GET/POST /api/collaborations/ - List user's collaborations or invite/apply."""

    serializer_class = CollaborationRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return (
            CollaborationRequest.objects.filter(
                Q(campaign__business__owner=user) | Q(creator__user=user)
            )
            .select_related('campaign__business', 'creator')
            .prefetch_related('deliverables', 'disputes')
        )

    def perform_create(self, serializer):
        user = self.request.user
        campaign = serializer.validated_data['campaign']
        creator = serializer.validated_data['creator']
        if campaign.business.owner == user:
            initiated_by = 'business'
        elif creator.user == user:
            initiated_by = 'creator'
        else:
            raise PermissionDenied('Only the campaign business owner or the creator can initiate a collaboration.')
        serializer.save(initiated_by=initiated_by, status='invited')


class CollaborationDetailAPIView(generics.RetrieveAPIView):
    serializer_class = CollaborationRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return (
            CollaborationRequest.objects.filter(
                Q(campaign__business__owner=user) | Q(creator__user=user)
            )
            .select_related('campaign__business', 'creator')
            .prefetch_related('deliverables', 'disputes')
        )


class CollaborationActionAPIView(APIView):
    """
    POST /api/collaborations/<pk>/<action>/
    Actions: accept, reject, negotiate, cancel
    Enforces actor permissions server-side.
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk, action):
        collab = _get_participant_collab(request.user, pk)
        is_business = collab.campaign.business.owner == request.user
        is_creator = collab.creator.user == request.user

        if action == 'accept':
            if not is_creator and collab.initiated_by == 'business':
                raise PermissionDenied('Only the invited creator can accept this invitation.')
            if not is_business and collab.initiated_by == 'creator':
                raise PermissionDenied('Only the business owner can accept this application.')
            if collab.status not in ('invited', 'negotiating'):
                return Response({'error': f'Cannot accept collaboration in status "{collab.status}".'}, status=status.HTTP_400_BAD_REQUEST)
            collab.status = 'accepted'
            collab.agreed_price = collab.proposed_price
            collab.save(update_fields=['status', 'agreed_price', 'updated_at'])
        elif action == 'reject':
            if collab.status not in ('invited', 'negotiating'):
                return Response({'error': f'Cannot reject collaboration in status "{collab.status}".'}, status=status.HTTP_400_BAD_REQUEST)
            collab.status = 'rejected'
            collab.save(update_fields=['status', 'updated_at'])
        elif action == 'negotiate':
            try:
                new_price = Decimal(str(request.data.get('proposed_price', '')))
            except (InvalidOperation, TypeError):
                return Response({'error': 'Valid proposed_price is required.'}, status=status.HTTP_400_BAD_REQUEST)
            if new_price <= 0:
                return Response({'error': 'proposed_price must be positive.'}, status=status.HTTP_400_BAD_REQUEST)
            collab.proposed_price = new_price
            collab.message = str(request.data.get('message', collab.message))[:1000]
            collab.status = 'negotiating'
            collab.save(update_fields=['proposed_price', 'message', 'status', 'updated_at'])
        elif action == 'cancel':
            if collab.status in ('completed', 'cancelled'):
                return Response({'error': f'Cannot cancel collaboration in status "{collab.status}".'}, status=status.HTTP_400_BAD_REQUEST)
            collab.status = 'cancelled'
            collab.save(update_fields=['status', 'updated_at'])
        else:
            return Response({'error': 'Unknown action.'}, status=status.HTTP_400_BAD_REQUEST)

        return Response(CollaborationRequestSerializer(collab).data)


class DeliverableSubmitAPIView(APIView):
    """POST /api/collaborations/<pk>/submit/ - Creator submits campaign proof URL & disclosure flag."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        collab = _get_participant_collab(request.user, pk)
        if collab.creator.user != request.user:
            raise PermissionDenied('Only the assigned creator can submit deliverables.')
        if collab.status not in ('accepted', 'funded', 'revision_requested'):
            return Response({'error': f'Cannot submit deliverable in status "{collab.status}".'}, status=status.HTTP_400_BAD_REQUEST)

        serializer = DeliverableSubmissionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        sub = serializer.save(collaboration=collab, status='submitted')
        collab.status = 'submitted'
        collab.save(update_fields=['status', 'updated_at'])
        return Response(DeliverableSubmissionSerializer(sub).data, status=status.HTTP_201_CREATED)


class DeliverableReviewAPIView(APIView):
    """POST /api/collaborations/<pk>/review/ - Business approves deliverable or requests revisions."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        collab = _get_participant_collab(request.user, pk)
        if collab.campaign.business.owner != request.user:
            raise PermissionDenied('Only the campaign business owner can review deliverables.')
        latest = collab.deliverables.order_by('-submitted_at').first()
        if not latest:
            return Response({'error': 'No deliverable submitted yet.'}, status=status.HTTP_400_BAD_REQUEST)

        decision = request.data.get('decision', '').strip().lower()
        feedback = str(request.data.get('feedback', '')).strip()[:1000]
        if decision == 'approve':
            latest.status = 'approved'
            latest.reviewer_feedback = feedback
            latest.reviewed_at = timezone.now()
            latest.save(update_fields=['status', 'reviewer_feedback', 'reviewed_at'])
            collab.status = 'approved'
            collab.save(update_fields=['status', 'updated_at'])
            # Increment creator's completed campaign counter
            creator = collab.creator
            creator.completed_campaigns_count = CollaborationRequest.objects.filter(
                creator=creator, status__in=('approved', 'completed')
            ).count()
            creator.save(update_fields=['completed_campaigns_count'])
        elif decision == 'revision':
            latest.status = 'revision_requested'
            latest.reviewer_feedback = feedback
            latest.reviewed_at = timezone.now()
            latest.save(update_fields=['status', 'reviewer_feedback', 'reviewed_at'])
            collab.status = 'revision_requested'
            collab.save(update_fields=['status', 'updated_at'])
        else:
            return Response({'error': 'decision must be "approve" or "revision".'}, status=status.HTTP_400_BAD_REQUEST)

        return Response(CollaborationRequestSerializer(collab).data)


class RaiseDisputeAPIView(APIView):
    """POST /api/collaborations/<pk>/dispute/ - Raise a dispute for admin resolution."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        collab = _get_participant_collab(request.user, pk)
        reason = str(request.data.get('reason', '')).strip()
        if not reason:
            return Response({'error': 'Please describe the reason for this dispute.'}, status=status.HTTP_400_BAD_REQUEST)
        dispute = Dispute.objects.create(collaboration=collab, raised_by=request.user, reason=reason, status='open')
        collab.status = 'disputed'
        collab.save(update_fields=['status', 'updated_at'])
        return Response(DisputeSerializer(dispute).data, status=status.HTTP_201_CREATED)
