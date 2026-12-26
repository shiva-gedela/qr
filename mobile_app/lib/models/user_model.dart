class UserModel {
  final int id;
  final String email;
  final String firstName;
  final String lastName;
  final String phone;
  final bool emailVerified;
  final bool isPremium;
  final String primaryRole;
  final bool isCreator;
  final bool isBusiness;
  final String city;
  final String preferredLanguage;

  UserModel({
    required this.id,
    required this.email,
    required this.firstName,
    required this.lastName,
    required this.phone,
    required this.emailVerified,
    required this.isPremium,
    this.primaryRole = 'general',
    this.isCreator = false,
    this.isBusiness = false,
    this.city = '',
    this.preferredLanguage = 'English',
  });

  String get fullName => '$firstName $lastName'.trim().isEmpty ? email : '$firstName $lastName'.trim();
  bool get hasCreatorRole => isCreator || primaryRole == 'creator';
  bool get hasBusinessRole => isBusiness || primaryRole == 'business';

  factory UserModel.fromJson(Map<String, dynamic> json) {
    return UserModel(
      id: json['id'] ?? 0,
      email: json['email'] ?? '',
      firstName: json['first_name'] ?? '',
      lastName: json['last_name'] ?? '',
      phone: json['phone'] ?? '',
      emailVerified: json['email_verified'] ?? false,
      isPremium: json['is_premium'] ?? false,
      primaryRole: json['primary_role'] ?? 'general',
      isCreator: json['is_creator'] ?? false,
      isBusiness: json['is_business'] ?? false,
      city: json['city'] ?? '',
      preferredLanguage: json['preferred_language'] ?? 'English',
    );
  }
}

