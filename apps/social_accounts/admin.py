from django.contrib import admin
from .models import SocialAccount, SocialMetricSnapshot


@admin.register(SocialAccount)
class SocialAccountAdmin(admin.ModelAdmin):
    list_display = (
        'creator', 'platform', 'handle', 'followers_count',
        'engagement_rate', 'metric_source', 'verification_status', 'last_synced_at',
    )
    list_filter = ('platform', 'metric_source', 'verification_status')
    search_fields = ('creator__display_name', 'handle', 'profile_url')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(SocialMetricSnapshot)
class SocialMetricSnapshotAdmin(admin.ModelAdmin):
    list_display = ('social_account', 'followers_count', 'engagement_rate', 'metric_source', 'recorded_at')
    list_filter = ('metric_source', 'recorded_at')
    readonly_fields = ('recorded_at',)
