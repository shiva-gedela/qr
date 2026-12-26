from django.contrib import admin
from .models import Campaign


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = ('title', 'business', 'platform', 'content_type', 'budget', 'target_location', 'status', 'moderation_status', 'created_at')
    list_filter = ('status', 'moderation_status', 'platform', 'content_type', 'target_location')
    search_fields = ('title', 'business__name', 'target_location', 'description')
    readonly_fields = ('uuid', 'slug', 'created_at', 'updated_at')
