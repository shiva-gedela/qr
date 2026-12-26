import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import '../constants.dart';
import '../models/creator_model.dart';

class CreatorService {
  static Future<Map<String, String>> _headers() async {
    final prefs = await SharedPreferences.getInstance();
    final jwt = prefs.getString('jwt_access');
    final token = prefs.getString('auth_token');
    return {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
      if (jwt != null && jwt.isNotEmpty)
        'Authorization': 'Bearer $jwt'
      else if (token != null && token.isNotEmpty)
        'Authorization': 'Token $token',
    };
  }

  static Future<List<CreatorCategoryModel>> getCategories() async {
    final res = await http
        .get(Uri.parse('${AppConstants.creatorsUrl}categories/'))
        .timeout(const Duration(seconds: 10));
    if (res.statusCode == 200) {
      final List data = jsonDecode(res.body);
      return data.map((e) => CreatorCategoryModel.fromJson(e)).toList();
    }
    return [];
  }

  static Future<Map<String, dynamic>> getMyDashboard() async {
    final res = await http
        .get(
          Uri.parse('${AppConstants.creatorsUrl}me/dashboard/'),
          headers: await _headers(),
        )
        .timeout(const Duration(seconds: 10));
    if (res.statusCode == 200) {
      return jsonDecode(res.body) as Map<String, dynamic>;
    }
    throw Exception('Failed to load creator dashboard (${res.statusCode})');
  }

  static Future<CreatorProfileModel> saveMyProfile(Map<String, dynamic> payload) async {
    final res = await http
        .post(
          Uri.parse('${AppConstants.creatorsUrl}me/'),
          headers: await _headers(),
          body: jsonEncode(payload),
        )
        .timeout(const Duration(seconds: 10));
    if (res.statusCode == 200 || res.statusCode == 201) {
      return CreatorProfileModel.fromJson(jsonDecode(res.body));
    }
    throw Exception('Failed to save profile: ${res.body}');
  }

  static Future<SocialAccountModel> addSocialAccount({
    required String platform,
    required String handle,
    required String profileUrl,
    int? followersCount,
    double? engagementRate,
  }) async {
    final res = await http
        .post(
          Uri.parse(AppConstants.socialAccountsUrl),
          headers: await _headers(),
          body: jsonEncode({
            'platform': platform,
            'handle': handle,
            'profile_url': profileUrl,
            if (followersCount != null) 'followers_count': followersCount,
            if (engagementRate != null) 'engagement_rate': engagementRate,
          }),
        )
        .timeout(const Duration(seconds: 10));
    if (res.statusCode == 201) {
      return SocialAccountModel.fromJson(jsonDecode(res.body));
    }
    throw Exception('Failed to link social account: ${res.body}');
  }

  static Future<CreatorRateCardModel> addRateCard({
    required String serviceType,
    String title = '',
    required double price,
    int turnaroundDays = 3,
  }) async {
    final res = await http
        .post(
          Uri.parse('${AppConstants.creatorsUrl}me/rate-cards/'),
          headers: await _headers(),
          body: jsonEncode({
            'service_type': serviceType,
            'title': title,
            'price': price.toStringAsFixed(2),
            'turnaround_days': turnaroundDays,
          }),
        )
        .timeout(const Duration(seconds: 10));
    if (res.statusCode == 201) {
      return CreatorRateCardModel.fromJson(jsonDecode(res.body));
    }
    throw Exception('Failed to add rate card: ${res.body}');
  }
}
