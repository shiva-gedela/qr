class CreatorCategoryModel {
  final int id;
  final String name;
  final String slug;
  final String description;
  final String icon;

  CreatorCategoryModel({
    required this.id,
    required this.name,
    required this.slug,
    this.description = '',
    this.icon = 'bi-stars',
  });

  factory CreatorCategoryModel.fromJson(Map<String, dynamic> json) {
    return CreatorCategoryModel(
      id: json['id'] ?? 0,
      name: json['name'] ?? '',
      slug: json['slug'] ?? '',
      description: json['description'] ?? '',
      icon: json['icon'] ?? 'bi-stars',
    );
  }
}

class SocialAccountModel {
  final int id;
  final String platform;
  final String platformDisplay;
  final String handle;
  final String profileUrl;
  final String metricSource;
  final String verificationStatus;
  final bool isApiVerified;
  final int? followersCount;
  final double? engagementRate;

  SocialAccountModel({
    required this.id,
    required this.platform,
    required this.platformDisplay,
    required this.handle,
    required this.profileUrl,
    required this.metricSource,
    required this.verificationStatus,
    required this.isApiVerified,
    this.followersCount,
    this.engagementRate,
  });

  factory SocialAccountModel.fromJson(Map<String, dynamic> json) {
    return SocialAccountModel(
      id: json['id'] ?? 0,
      platform: json['platform'] ?? '',
      platformDisplay: json['platform_display'] ?? '',
      handle: json['handle'] ?? '',
      profileUrl: json['profile_url'] ?? '',
      metricSource: json['metric_source'] ?? 'manual_entry',
      verificationStatus: json['verification_status'] ?? 'unverified',
      isApiVerified: json['is_api_verified'] ?? false,
      followersCount: json['followers_count'],
      engagementRate: json['engagement_rate'] != null
          ? double.tryParse(json['engagement_rate'].toString())
          : null,
    );
  }
}

class CreatorRateCardModel {
  final int id;
  final String serviceType;
  final String displayTitle;
  final String description;
  final double price;
  final int turnaroundDays;
  final int revisionsIncluded;

  CreatorRateCardModel({
    required this.id,
    required this.serviceType,
    required this.displayTitle,
    this.description = '',
    required this.price,
    this.turnaroundDays = 3,
    this.revisionsIncluded = 1,
  });

  factory CreatorRateCardModel.fromJson(Map<String, dynamic> json) {
    return CreatorRateCardModel(
      id: json['id'] ?? 0,
      serviceType: json['service_type'] ?? '',
      displayTitle: json['display_title'] ?? json['service_type_display'] ?? '',
      description: json['description'] ?? '',
      price: double.tryParse(json['price'].toString()) ?? 0,
      turnaroundDays: json['turnaround_days'] ?? 3,
      revisionsIncluded: json['revisions_included'] ?? 1,
    );
  }
}

class CreatorPortfolioItemModel {
  final int id;
  final String title;
  final String brandName;
  final String platform;
  final String contentUrl;
  final String resultSummary;
  final bool isManualMetric;
  final bool isHighlighted;

  CreatorPortfolioItemModel({
    required this.id,
    required this.title,
    this.brandName = '',
    required this.platform,
    this.contentUrl = '',
    this.resultSummary = '',
    this.isManualMetric = true,
    this.isHighlighted = false,
  });

  factory CreatorPortfolioItemModel.fromJson(Map<String, dynamic> json) {
    return CreatorPortfolioItemModel(
      id: json['id'] ?? 0,
      title: json['title'] ?? '',
      brandName: json['brand_name'] ?? '',
      platform: json['platform'] ?? 'instagram',
      contentUrl: json['content_url'] ?? '',
      resultSummary: json['result_summary'] ?? '',
      isManualMetric: json['is_manual_metric'] ?? true,
      isHighlighted: json['is_highlighted'] ?? false,
    );
  }
}

class CreatorProfileModel {
  final int id;
  final String displayName;
  final String slug;
  final String tagline;
  final String bio;
  final String city;
  final String state;
  final bool isVerified;
  final String verificationStatus;
  final double? startingPrice;
  final int totalReportedFollowers;
  final List<String> languages;
  final List<CreatorCategoryModel> categories;
  final List<SocialAccountModel> socialAccounts;
  final List<CreatorRateCardModel> rateCards;
  final List<CreatorPortfolioItemModel> portfolioItems;

  CreatorProfileModel({
    required this.id,
    required this.displayName,
    required this.slug,
    this.tagline = '',
    this.bio = '',
    this.city = 'Hyderabad',
    this.state = 'Telangana',
    this.isVerified = false,
    this.verificationStatus = 'unverified',
    this.startingPrice,
    this.totalReportedFollowers = 0,
    this.languages = const [],
    this.categories = const [],
    this.socialAccounts = const [],
    this.rateCards = const [],
    this.portfolioItems = const [],
  });

  factory CreatorProfileModel.fromJson(Map<String, dynamic> json) {
    return CreatorProfileModel(
      id: json['id'] ?? 0,
      displayName: json['display_name'] ?? '',
      slug: json['slug'] ?? '',
      tagline: json['tagline'] ?? '',
      bio: json['bio'] ?? '',
      city: json['city'] ?? 'Hyderabad',
      state: json['state'] ?? 'Telangana',
      isVerified: json['is_verified'] ?? false,
      verificationStatus: json['verification_status'] ?? 'unverified',
      startingPrice: json['starting_price'] != null
          ? double.tryParse(json['starting_price'].toString())
          : null,
      totalReportedFollowers: json['total_reported_followers'] ?? 0,
      languages: List<String>.from(json['languages'] ?? []),
      categories: (json['categories'] as List? ?? [])
          .map((e) => CreatorCategoryModel.fromJson(e))
          .toList(),
      socialAccounts: (json['social_accounts'] as List? ?? [])
          .map((e) => SocialAccountModel.fromJson(e))
          .toList(),
      rateCards: (json['rate_cards'] as List? ?? [])
          .map((e) => CreatorRateCardModel.fromJson(e))
          .toList(),
      portfolioItems: (json['portfolio_items'] as List? ?? [])
          .map((e) => CreatorPortfolioItemModel.fromJson(e))
          .toList(),
    );
  }
}
