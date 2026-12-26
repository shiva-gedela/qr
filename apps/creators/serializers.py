from rest_framework import serializers
from apps.social_accounts.serializers import SocialAccountSerializer
from .models import CreatorCategory, CreatorProfile, CreatorRateCard, CreatorPortfolioItem


class CreatorCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = CreatorCategory
        fields = ['id', 'name', 'slug', 'description', 'icon', 'order']


class CreatorRateCardSerializer(serializers.ModelSerializer):
    service_type_display = serializers.CharField(source='get_service_type_display', read_only=True)
    display_title = serializers.CharField(read_only=True)

    class Meta:
        model = CreatorRateCard
        fields = [
            'id', 'service_type', 'service_type_display', 'title', 'display_title',
            'description', 'price', 'currency', 'turnaround_days',
            'revisions_included', 'is_active', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError('Price must be greater than zero.')
        return value


class CreatorPortfolioItemSerializer(serializers.ModelSerializer):
    platform_display = serializers.CharField(source='get_platform_display', read_only=True)
    thumbnail_url = serializers.SerializerMethodField()

    class Meta:
        model = CreatorPortfolioItem
        fields = [
            'id', 'title', 'brand_name', 'platform', 'platform_display',
            'content_url', 'thumbnail', 'thumbnail_url', 'description',
            'result_summary', 'is_manual_metric', 'is_highlighted',
            'published_date', 'created_at',
        ]
        read_only_fields = ['id', 'is_manual_metric', 'created_at']

    def get_thumbnail_url(self, obj):
        return obj.thumbnail.url if obj.thumbnail else ''


class CreatorProfilePublicSerializer(serializers.ModelSerializer):
    categories = CreatorCategorySerializer(many=True, read_only=True)
    social_accounts = SocialAccountSerializer(many=True, read_only=True)
    rate_cards = serializers.SerializerMethodField()
    portfolio_items = CreatorPortfolioItemSerializer(many=True, read_only=True)
    profile_image_url = serializers.CharField(read_only=True)
    is_verified = serializers.BooleanField(read_only=True)
    starting_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True, allow_null=True)
    total_reported_followers = serializers.IntegerField(read_only=True)
    has_verified_social_metrics = serializers.BooleanField(read_only=True)
    availability_display = serializers.CharField(source='get_availability_status_display', read_only=True)

    class Meta:
        model = CreatorProfile
        fields = [
            'id', 'uuid', 'display_name', 'slug', 'tagline', 'bio',
            'profile_image_url', 'categories', 'city', 'state', 'country',
            'audience_locations', 'languages',
            'availability_status', 'availability_display',
            'verification_status', 'is_verified', 'is_featured',
            'allow_public_indexing', 'rating_avg', 'review_count',
            'completed_campaigns_count', 'starting_price',
            'total_reported_followers', 'has_verified_social_metrics',
            'social_accounts', 'rate_cards', 'portfolio_items',
            'created_at', 'updated_at',
        ]

    def get_rate_cards(self, obj):
        return CreatorRateCardSerializer(obj.rate_cards.filter(is_active=True), many=True).data


class CreatorProfileWriteSerializer(serializers.ModelSerializer):
    category_ids = serializers.PrimaryKeyRelatedField(
        queryset=CreatorCategory.objects.filter(is_active=True),
        many=True,
        write_only=True,
        required=False,
        source='categories',
    )

    class Meta:
        model = CreatorProfile
        fields = [
            'display_name', 'tagline', 'bio', 'profile_image', 'cover_image',
            'category_ids', 'city', 'state', 'country',
            'audience_locations', 'languages',
            'availability_status', 'allow_public_indexing',
        ]

    def validate_languages(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('Languages must be a list of strings.')
        return [str(v).strip() for v in value if str(v).strip()][:10]

    def validate_audience_locations(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('Audience locations must be a list of strings.')
        return [str(v).strip() for v in value if str(v).strip()][:15]
