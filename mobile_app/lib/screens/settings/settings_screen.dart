import 'package:flutter/material.dart';
import '../../constants.dart';
import '../../services/theme_service.dart';
import '../auth/role_selector_screen.dart';

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  final _urlCtrl = TextEditingController(text: AppConstants.baseUrl);

  @override
  void dispose() {
    _urlCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final isDark = ThemeService.instance.isDarkMode;
    return Scaffold(
      appBar: AppBar(title: const Text('Settings')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            child: SwitchListTile(
              title: const Text('Dark Theme'),
              subtitle: const Text('Switch between light and dark mode'),
              value: isDark,
              onChanged: (v) async {
                await ThemeService.instance.setDarkMode(v);
                if (mounted) setState(() {});
              },
            ),
          ),
          Card(
            child: ListTile(
              leading: const Icon(Icons.switch_account),
              title: const Text('Marketplace Role'),
              subtitle: const Text('Creator, Business Owner, or Event Host'),
              trailing: const Icon(Icons.chevron_right),
              onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const RoleSelectorScreen())),
            ),
          ),
          const SizedBox(height: 12),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Text('Backend Server URL', style: TextStyle(fontWeight: FontWeight.bold)),
                  const SizedBox(height: 8),
                  TextField(
                    controller: _urlCtrl,
                    decoration: const InputDecoration(border: OutlineInputBorder(), isDense: true),
                  ),
                  const SizedBox(height: 10),
                  ElevatedButton(
                    onPressed: () async {
                      final messenger = ScaffoldMessenger.of(context);
                      await AppConstants.setBaseUrl(_urlCtrl.text);
                      messenger.showSnackBar(SnackBar(content: Text('Saved: ${AppConstants.baseUrl}')));
                    },
                    child: const Text('Save Server URL'),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
