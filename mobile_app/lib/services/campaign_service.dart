import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import '../constants.dart';

class CampaignService {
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

  static Future<List<dynamic>> getMarketplaceCampaigns({String? city}) async {
    final uri = Uri.parse('${AppConstants.campaignsUrl}marketplace/')
        .replace(queryParameters: city != null && city.isNotEmpty ? {'city': city} : null);
    final res = await http.get(uri).timeout(const Duration(seconds: 10));
    if (res.statusCode == 200) {
      final decoded = jsonDecode(res.body);
      return decoded is List ? decoded : (decoded['results'] ?? []);
    }
    throw Exception('Failed to load campaigns (${res.statusCode})');
  }

  static Future<List<dynamic>> getMyCollaborations() async {
    final res = await http
        .get(Uri.parse(AppConstants.collaborationsUrl), headers: await _headers())
        .timeout(const Duration(seconds: 10));
    if (res.statusCode == 200) {
      final decoded = jsonDecode(res.body);
      return decoded is List ? decoded : (decoded['results'] ?? []);
    }
    throw Exception('Failed to load collaborations (${res.statusCode})');
  }

  static Future<Map<String, dynamic>> collaborationAction(int id, String action, {Map<String, dynamic>? body}) async {
    final res = await http
        .post(
          Uri.parse('${AppConstants.collaborationsUrl}$id/$action/'),
          headers: await _headers(),
          body: jsonEncode(body ?? {}),
        )
        .timeout(const Duration(seconds: 10));
    if (res.statusCode == 200 || res.statusCode == 201) {
      return jsonDecode(res.body) as Map<String, dynamic>;
    }
    throw Exception('Action $action failed: ${res.body}');
  }
}
