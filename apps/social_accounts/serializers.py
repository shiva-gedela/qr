from rest_framework import serializers
from .models import SocialAccount, SocialMetricSnapshot


class SocialMetricSnapshotSerializer(serializers.ModelSerializer):
    metric_source_display = serializers.CharField(source='get_metric_source_display', read_only=True)

    class Meta:
        model = SocialMetricSnapshot
        fields = [
            'id', 'followers_count', 'engagement_rate', 'avg_views',
            'metric_source', 'metric_source_display', 'recorded_at',
        ]
        read_only_fields = fields


class SocialAccountSerializer(serializers.ModelSerializer):
    platform_display = serializers.CharField(source='get_platform_display', read_only=True)
    metric_source_display = serializers.CharField(source='get_metric_source_display', read_only=True)
    verification_status_display = serializers.CharField(source='get_verification_status_display', read_only=True)
    is_api_verified = serializers.BooleanField(read_only=True)

    class Meta:
        model = SocialAccount
        fields = [
            'id', 'platform', 'platform_display', 'handle', 'profile_url',
            'metric_source', 'metric_source_display',
            'verification_status', 'verification_status_display',
            'is_api_verified', 'followers_count', 'engagement_rate',
            'avg_views', 'last_synced_at', 'created_at', 'updated_at',
        ]
        # Clients can NEVER self-assign official API verification flags
        read_only_fields = [
            'id', 'metric_source', 'verification_status',
            'is_api_verified', 'last_synced_at', 'created_at', 'updated_at',
        ]

    def validate_profile_url(self, value):
        cleaned = value.strip()
        if not cleaned.startswith(('https://', 'http://')):
            raise serializers.ValidationError('Profile URL must start with https:// or http://')
        return cleaned

    def validate_handle(self, value):
        return value.strip()

    def validate_engagement_rate(self, value):
        if value is not None and (value < 0 or value > 100):
            raise serializers.ValidationError('Engagement rate must be between 0 and 100.')
        return value
