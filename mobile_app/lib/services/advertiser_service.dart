import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import '../constants.dart';

class AdvertiserService {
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

  static Future<Map<String, dynamic>> getDashboard() async {
    final res = await http
        .get(
          Uri.parse('${AppConstants.businessUrl}advertiser/dashboard/'),
          headers: await _headers(),
        )
        .timeout(const Duration(seconds: 10));
    if (res.statusCode == 200) {
      return jsonDecode(res.body) as Map<String, dynamic>;
    }
    throw Exception('Failed to load advertiser dashboard (${res.statusCode})');
  }

  static Future<Map<String, dynamic>> requestVerification(int businessId) async {
    final res = await http
        .post(
          Uri.parse('${AppConstants.businessUrl}$businessId/request-verification/'),
          headers: await _headers(),
        )
        .timeout(const Duration(seconds: 10));
    if (res.statusCode == 200) {
      return jsonDecode(res.body) as Map<String, dynamic>;
    }
    throw Exception('Failed to request verification: ${res.body}');
  }
}
