from rest_framework import serializers
from apps.business.models import Business
from .models import Campaign


class CampaignSerializer(serializers.ModelSerializer):
    business_name = serializers.CharField(source='business.name', read_only=True)
    business_city = serializers.CharField(source='business.city', read_only=True)
    platform_display = serializers.CharField(source='get_platform_display', read_only=True)
    content_type_display = serializers.CharField(source='get_content_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Campaign
        fields = [
            'id', 'uuid', 'business', 'business_name', 'business_city',
            'title', 'slug', 'description', 'product_details',
            'target_audience', 'target_location', 'platform', 'platform_display',
            'content_type', 'content_type_display', 'budget', 'creators_required',
            'start_date', 'end_date', 'instructions', 'deliverables',
            'disclosure_required', 'status', 'status_display',
            'moderation_status', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'uuid', 'slug', 'moderation_status', 'created_at', 'updated_at']

    def validate_business(self, value):
        req = self.context.get('request')
        if req and req.user.is_authenticated and value.owner != req.user and not req.user.is_staff:
            raise serializers.ValidationError('You can only create campaigns for your own business.')
        return value

    def validate_budget(self, value):
        if value <= 0:
            raise serializers.ValidationError('Campaign budget must be greater than zero.')
        return value
