import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import '../../constants.dart';
import '../../services/auth_service.dart';
import '../../theme/design_tokens.dart';

class NotificationsScreen extends StatefulWidget {
  const NotificationsScreen({super.key});

  @override
  State<NotificationsScreen> createState() => _NotificationsScreenState();
}

class _NotificationsScreenState extends State<NotificationsScreen> {
  bool _loading = true;
  String? _error;
  List<dynamic> _items = [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final res = await http
          .get(Uri.parse('${AppConstants.apiBaseUrl}/notifications/'), headers: await AuthService.authHeaders())
          .timeout(const Duration(seconds: 10));
      if (res.statusCode == 200) {
        final decoded = jsonDecode(res.body);
        setState(() {
          _items = decoded is List ? decoded : (decoded['results'] ?? []);
          _loading = false;
        });
      } else {
        setState(() {
          _error = 'Sign in to view notifications (HTTP ${res.statusCode}).';
          _loading = false;
        });
      }
    } catch (e) {
      setState(() {
        _error = 'Could not load notifications: $e';
        _loading = false;
      });
    }
  }

  Future<void> _markRead(int id) async {
    await http.post(
      Uri.parse('${AppConstants.apiBaseUrl}/notifications/$id/read/'),
      headers: await AuthService.authHeaders(),
    );
    _load();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Notifications')),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(child: Padding(padding: const EdgeInsets.all(24), child: Text(_error!, textAlign: TextAlign.center)))
              : RefreshIndicator(
                  onRefresh: _load,
                  child: _items.isEmpty
                      ? ListView(
                          children: const [
                            SizedBox(height: 120),
                            Icon(Icons.notifications_none, size: 54, color: QrxTokens.muted),
                            SizedBox(height: 8),
                            Center(child: Text('You are all caught up!', style: TextStyle(color: QrxTokens.muted))),
                          ],
                        )
                      : ListView.builder(
                          padding: const EdgeInsets.all(12),
                          itemCount: _items.length,
                          itemBuilder: (context, idx) {
                            final n = _items[idx];
                            final isRead = n['is_read'] == true;
                            return Card(
                              margin: const EdgeInsets.only(bottom: 10),
                              child: ListTile(
                                leading: Icon(
                                  isRead ? Icons.mark_email_read_outlined : Icons.notifications_active,
                                  color: isRead ? QrxTokens.muted : QrxTokens.primary,
                                ),
                                title: Text(n['title'] ?? '', style: TextStyle(fontWeight: isRead ? FontWeight.normal : FontWeight.bold)),
                                subtitle: Text(n['body'] ?? ''),
                                onTap: isRead ? null : () => _markRead(n['id']),
                              ),
                            );
                          },
                        ),
                ),
    );
  }
}
