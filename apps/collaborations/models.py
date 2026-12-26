import uuid
from django.conf import settings
from django.db import models


class CollaborationRequest(models.Model):
    """Represents a campaign invitation/booking lifecycle between a Business and a Creator."""

    INITIATOR_CHOICES = [
        ('business', 'Business Invited Creator'),
        ('creator', 'Creator Applied to Campaign'),
    ]

    STATUS_CHOICES = [
        ('invited', 'Invited'),
        ('negotiating', 'Negotiating Price'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('funded', 'Payment Completed (Milestone Active)'),
        ('submitted', 'Deliverable Submitted'),
        ('revision_requested', 'Revision Requested'),
        ('approved', 'Deliverable Approved'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('disputed', 'Disputed'),
    ]

    id = models.BigAutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    campaign = models.ForeignKey('campaigns.Campaign', on_delete=models.CASCADE, related_name='collaborations')
    creator = models.ForeignKey('creators.CreatorProfile', on_delete=models.CASCADE, related_name='collaborations')
    initiated_by = models.CharField(max_length=20, choices=INITIATOR_CHOICES, default='business')

    proposed_price = models.DecimalField(max_digits=12, decimal_places=2)
    agreed_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    deliverables_summary = models.TextField(blank=True)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=25, choices=STATUS_CHOICES, default='invited')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'collaboration_requests'
        unique_together = ('campaign', 'creator')
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['campaign', 'status']),
            models.Index(fields=['creator', 'status']),
        ]

    def __str__(self):
        return f"{self.campaign.title} <-> {self.creator.display_name} [{self.status}]"


class DeliverableSubmission(models.Model):
    """Proof of published campaign content submitted by a Creator for Business review."""

    STATUS_CHOICES = [
        ('submitted', 'Submitted for Review'),
        ('revision_requested', 'Revision Requested'),
        ('approved', 'Approved'),
    ]

    id = models.BigAutoField(primary_key=True)
    collaboration = models.ForeignKey(CollaborationRequest, on_delete=models.CASCADE, related_name='deliverables')
    content_url = models.URLField(max_length=500)
    caption_note = models.TextField(blank=True)
    disclosure_included = models.BooleanField(default=True, help_text='Sponsored disclosure (#ad / Paid Partnership) included')
    proof_file = models.FileField(upload_to='collaborations/proofs/', blank=True, null=True)
    status = models.CharField(max_length=25, choices=STATUS_CHOICES, default='submitted')
    reviewer_feedback = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'deliverable_submissions'
        ordering = ['-submitted_at']


class Dispute(models.Model):
    """Escalated dispute on a collaboration for admin resolution."""

    STATUS_CHOICES = [
        ('open', 'Open'),
        ('under_review', 'Under Admin Review'),
        ('resolved_refund', 'Resolved — Refund'),
        ('resolved_release', 'Resolved — Release to Creator'),
        ('closed', 'Closed'),
    ]

    id = models.BigAutoField(primary_key=True)
    collaboration = models.ForeignKey(CollaborationRequest, on_delete=models.CASCADE, related_name='disputes')
    raised_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='raised_disputes')
    reason = models.TextField()
    status = models.CharField(max_length=25, choices=STATUS_CHOICES, default='open')
    resolution_notes = models.TextField(blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_disputes',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'collaboration_disputes'
        ordering = ['-created_at']
