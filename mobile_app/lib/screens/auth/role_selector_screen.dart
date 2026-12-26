import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import '../../constants.dart';

class RoleSelectorScreen extends StatefulWidget {
  const RoleSelectorScreen({Key? key}) : super(key: key);

  @override
  State<RoleSelectorScreen> createState() => _RoleSelectorScreenState();
}

class _RoleSelectorScreenState extends State<RoleSelectorScreen> {
  String _selectedRole = 'creator';
  bool _saving = false;
  String? _statusMsg;

  Future<void> _saveRole() async {
    setState(() {
      _saving = true;
      _statusMsg = null;
    });
    try {
      final prefs = await SharedPreferences.getInstance();
      final jwt = prefs.getString('jwt_access');
      final token = prefs.getString('auth_token');
      final headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        if (jwt != null && jwt.isNotEmpty)
          'Authorization': 'Bearer $jwt'
        else if (token != null && token.isNotEmpty)
          'Authorization': 'Token $token',
      };
      final res = await http
          .patch(
            Uri.parse(AppConstants.rolesUrl),
            headers: headers,
            body: jsonEncode({'primary_role': _selectedRole}),
          )
          .timeout(const Duration(seconds: 10));
      if (res.statusCode == 200) {
        setState(() => _statusMsg = 'Role updated to $_selectedRole.');
      } else {
        setState(() => _statusMsg = 'Failed (${res.statusCode}): sign in first.');
      }
    } catch (e) {
      setState(() => _statusMsg = 'Error: $e');
    } finally {
      setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Choose Your Role')),
      body: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text(
              'How will you use QRouteX?',
              style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 16),
            _roleCard('creator', 'Creator / Influencer', 'Showcase social accounts, rate cards & collaborate with brands', Icons.star),
            _roleCard('business', 'Business Owner / Advertiser', 'Discover creators, run campaigns & track bookings', Icons.storefront),
            _roleCard('event_host', 'Event Host', 'Create event QR invitations, RSVPs & galleries', Icons.qr_code_2),
            const SizedBox(height: 20),
            ElevatedButton(
              onPressed: _saving ? null : _saveRole,
              child: _saving ? const CircularProgressIndicator() : const Text('Save Role'),
            ),
            if (_statusMsg != null) ...[
              const SizedBox(height: 12),
              Text(_statusMsg!, textAlign: TextAlign.center),
            ],
          ],
        ),
      ),
    );
  }

  Widget _roleCard(String value, String title, String desc, IconData icon) {
    final selected = _selectedRole == value;
    return Card(
      color: selected ? AppConstants.purpleSurface : null,
      margin: const EdgeInsets.only(bottom: 12),
      child: RadioListTile<String>(
        value: value,
        groupValue: _selectedRole,
        onChanged: (v) => setState(() => _selectedRole = v ?? value),
        title: Row(
          children: [
            Icon(icon, size: 18, color: AppConstants.primaryColor),
            const SizedBox(width: 8),
            Text(title, style: const TextStyle(fontWeight: FontWeight.bold)),
          ],
        ),
        subtitle: Text(desc, style: const TextStyle(fontSize: 12)),
      ),
    );
  }
}
