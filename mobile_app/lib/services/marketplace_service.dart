import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import '../constants.dart';
import '../models/creator_model.dart';

class MarketplaceService {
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

  static Future<List<CreatorProfileModel>> searchCreators({
    String? query,
    String? city,
    String? category,
    String? platform,
    double? maxBudget,
    bool verifiedOnly = false,
  }) async {
    final params = <String, String>{};
    if (query != null && query.trim().isNotEmpty) params['q'] = query.trim();
    if (city != null && city.trim().isNotEmpty) params['city'] = city.trim();
    if (category != null && category.trim().isNotEmpty) params['category'] = category.trim();
    if (platform != null && platform.trim().isNotEmpty) params['platform'] = platform.trim();
    if (maxBudget != null) params['max_budget'] = maxBudget.toStringAsFixed(0);
    if (verifiedOnly) params['verified'] = 'true';

    final uri = Uri.parse('${AppConstants.marketplaceUrl}creators/').replace(queryParameters: params);
    final res = await http.get(uri).timeout(const Duration(seconds: 10));
    if (res.statusCode == 200) {
      final decoded = jsonDecode(res.body);
      final List list = decoded is List ? decoded : (decoded['results'] ?? []);
      return list.map((e) => CreatorProfileModel.fromJson(e)).toList();
    }
    throw Exception('Failed to load creators (${res.statusCode})');
  }

  static Future<bool> toggleSaveCreator(int creatorId) async {
    final res = await http
        .post(
          Uri.parse('${AppConstants.marketplaceUrl}creators/$creatorId/toggle-save/'),
          headers: await _headers(),
        )
        .timeout(const Duration(seconds: 10));
    if (res.statusCode == 200 || res.statusCode == 201) {
      return (jsonDecode(res.body)['saved'] ?? false) == true;
    }
    throw Exception('Failed to update shortlist (${res.statusCode})');
  }
}
