from django.contrib import admin
from .models import CollaborationRequest, DeliverableSubmission, Dispute


@admin.register(CollaborationRequest)
class CollaborationRequestAdmin(admin.ModelAdmin):
    list_display = ('campaign', 'creator', 'initiated_by', 'proposed_price', 'agreed_price', 'status', 'updated_at')
    list_filter = ('status', 'initiated_by')
    search_fields = ('campaign__title', 'creator__display_name')


@admin.register(DeliverableSubmission)
class DeliverableSubmissionAdmin(admin.ModelAdmin):
    list_display = ('collaboration', 'content_url', 'disclosure_included', 'status', 'submitted_at')
    list_filter = ('status', 'disclosure_included')


@admin.register(Dispute)
class DisputeAdmin(admin.ModelAdmin):
    list_display = ('collaboration', 'raised_by', 'status', 'resolved_by', 'created_at', 'resolved_at')
    list_filter = ('status',)
