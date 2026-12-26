import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import '../../constants.dart';
import '../../services/auth_service.dart';
import '../../theme/design_tokens.dart';

class MessagesScreen extends StatefulWidget {
  final int collaborationId;
  final String title;

  const MessagesScreen({super.key, required this.collaborationId, this.title = 'Collaboration Chat'});

  @override
  State<MessagesScreen> createState() => _MessagesScreenState();
}

class _MessagesScreenState extends State<MessagesScreen> {
  final _ctrl = TextEditingController();
  bool _loading = true;
  String? _error;
  List<dynamic> _messages = [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final res = await http
          .get(
            Uri.parse('${AppConstants.messagingUrl}collaboration/${widget.collaborationId}/'),
            headers: await AuthService.authHeaders(),
          )
          .timeout(const Duration(seconds: 10));
      if (res.statusCode == 200) {
        setState(() {
          _messages = List<dynamic>.from(jsonDecode(res.body));
          _loading = false;
        });
      } else {
        setState(() {
          _error = 'Unable to load messages (HTTP ${res.statusCode}).';
          _loading = false;
        });
      }
    } catch (e) {
      setState(() {
        _error = '$e';
        _loading = false;
      });
    }
  }

  Future<void> _send() async {
    final text = _ctrl.text.trim();
    if (text.isEmpty) return;
    _ctrl.clear();
    final res = await http.post(
      Uri.parse('${AppConstants.messagingUrl}collaboration/${widget.collaborationId}/'),
      headers: await AuthService.authHeaders(),
      body: jsonEncode({'body': text}),
    );
    if (res.statusCode == 201) {
      _load();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(widget.title)),
      body: Column(
        children: [
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : _error != null
                    ? Center(child: Text(_error!))
                    : _messages.isEmpty
                        ? const Center(child: Text('No messages yet. Start the conversation!', style: TextStyle(color: QrxTokens.muted)))
                        : ListView.builder(
                            padding: const EdgeInsets.all(12),
                            itemCount: _messages.length,
                            itemBuilder: (context, idx) {
                              final m = _messages[idx];
                              return Card(
                                margin: const EdgeInsets.only(bottom: 8),
                                child: ListTile(
                                  title: Text(m['sender_name'] ?? m['sender_email'] ?? '', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
                                  subtitle: Text(m['body'] ?? ''),
                                ),
                              );
                            },
                          ),
          ),
          SafeArea(
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _ctrl,
                      decoration: const InputDecoration(hintText: 'Write a message...', border: OutlineInputBorder(), isDense: true),
                    ),
                  ),
                  const SizedBox(width: 8),
                  IconButton.filled(onPressed: _send, icon: const Icon(Icons.send)),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
