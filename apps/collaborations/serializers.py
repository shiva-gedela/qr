from rest_framework import serializers
from .models import CollaborationRequest, DeliverableSubmission, Dispute


class DeliverableSubmissionSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = DeliverableSubmission
        fields = [
            'id', 'collaboration', 'content_url', 'caption_note',
            'disclosure_included', 'proof_file', 'status', 'status_display',
            'reviewer_feedback', 'submitted_at', 'reviewed_at',
        ]
        read_only_fields = ['id', 'collaboration', 'status', 'reviewer_feedback', 'submitted_at', 'reviewed_at']


class DisputeSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Dispute
        fields = [
            'id', 'collaboration', 'raised_by', 'reason', 'status',
            'status_display', 'resolution_notes', 'created_at', 'resolved_at',
        ]
        read_only_fields = ['id', 'collaboration', 'raised_by', 'status', 'resolution_notes', 'created_at', 'resolved_at']


class CollaborationRequestSerializer(serializers.ModelSerializer):
    campaign_title = serializers.CharField(source='campaign.title', read_only=True)
    business_name = serializers.CharField(source='campaign.business.name', read_only=True)
    creator_name = serializers.CharField(source='creator.display_name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    deliverables = DeliverableSubmissionSerializer(many=True, read_only=True)
    disputes = DisputeSerializer(many=True, read_only=True)

    class Meta:
        model = CollaborationRequest
        fields = [
            'id', 'uuid', 'campaign', 'campaign_title', 'business_name',
            'creator', 'creator_name', 'initiated_by',
            'proposed_price', 'agreed_price', 'deliverables_summary',
            'message', 'status', 'status_display',
            'deliverables', 'disputes', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'uuid', 'initiated_by', 'agreed_price', 'status', 'created_at', 'updated_at']
