import 'package:flutter/material.dart';
import '../../constants.dart';
import '../../services/advertiser_service.dart';

class AdvertiserDashboardScreen extends StatefulWidget {
  const AdvertiserDashboardScreen({Key? key}) : super(key: key);

  @override
  State<AdvertiserDashboardScreen> createState() => _AdvertiserDashboardScreenState();
}

class _AdvertiserDashboardScreenState extends State<AdvertiserDashboardScreen> {
  bool _loading = true;
  String? _error;
  List<dynamic> _businesses = [];
  List<dynamic> _plans = [];
  Map<String, dynamic> _stats = {};
  Map<String, dynamic> _limits = {};
  Map<String, dynamic>? _subscription;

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
      final data = await AdvertiserService.getDashboard();
      setState(() {
        _businesses = data['businesses'] ?? [];
        _plans = data['plans'] ?? [];
        _stats = Map<String, dynamic>.from(data['stats'] ?? {});
        _limits = Map<String, dynamic>.from(data['limits'] ?? {});
        _subscription = data['subscription'];
        _loading = false;
      });
    } catch (e) {
      setState(() {
        _error = e.toString();
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Business Advertiser Hub'),
        actions: [IconButton(icon: const Icon(Icons.refresh), onPressed: _load)],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(child: Padding(padding: const EdgeInsets.all(24), child: Text(_error!)))
              : RefreshIndicator(
                  onRefresh: _load,
                  child: ListView(
                    padding: const EdgeInsets.all(16),
                    children: [
                      Container(
                        padding: const EdgeInsets.all(20),
                        decoration: BoxDecoration(
                          gradient: AppConstants.darkCardGradient,
                          borderRadius: BorderRadius.circular(20),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Text(
                              'Advertiser Dashboard',
                              style: TextStyle(color: Colors.white, fontSize: 22, fontWeight: FontWeight.bold),
                            ),
                            const SizedBox(height: 6),
                            Text(
                              _subscription != null
                                  ? 'Plan: ${_subscription!['plan']?['name'] ?? 'Business'}'
                                  : 'Plan: Starter Free',
                              style: const TextStyle(color: Colors.white70),
                            ),
                            const SizedBox(height: 6),
                            Text(
                              'Campaign Quota: ${_limits['max_active_campaigns'] ?? 1} · Requests/mo: ${_limits['max_collab_requests_per_month'] ?? 2}',
                              style: const TextStyle(color: Colors.white70, fontSize: 12),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(height: 16),
                      Row(
                        children: [
                          _statTile('Businesses', '${_stats['business_count'] ?? 0}'),
                          const SizedBox(width: 8),
                          _statTile('Verified', '${_stats['verified_count'] ?? 0}'),
                          const SizedBox(width: 8),
                          _statTile('Bookings', '${_stats['total_bookings'] ?? 0}'),
                        ],
                      ),
                      const SizedBox(height: 20),
                      const Text('Your Businesses', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                      const SizedBox(height: 8),
                      ..._businesses.map(
                        (b) => Card(
                          child: ListTile(
                            title: Text(b['name'] ?? ''),
                            subtitle: Text('${b['category_display'] ?? ''} · ${b['city'] ?? ''}'),
                            trailing: Chip(
                              label: Text(
                                (b['is_verified'] == true || b['verification_status'] == 'verified')
                                    ? 'Verified'
                                    : (b['verification_status'] == 'pending' ? 'Pending' : 'Unverified'),
                                style: const TextStyle(fontSize: 11),
                              ),
                            ),
                          ),
                        ),
                      ),
                      const SizedBox(height: 20),
                      const Text('Business Plans', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                      const SizedBox(height: 8),
                      ..._plans.map(
                        (p) => Card(
                          child: ListTile(
                            title: Text(p['name'] ?? ''),
                            subtitle: Text(p['description'] ?? '', maxLines: 2, overflow: TextOverflow.ellipsis),
                            trailing: Text(
                              p['price_display'] ?? '',
                              style: const TextStyle(fontWeight: FontWeight.bold, color: AppConstants.primaryColor),
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
    );
  }

  Widget _statTile(String label, String value) {
    return Expanded(
      child: Card(
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 14, horizontal: 8),
          child: Column(
            children: [
              Text(value, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold, color: AppConstants.primaryColor)),
              const SizedBox(height: 2),
              Text(label, style: const TextStyle(fontSize: 12, color: AppConstants.textMuted)),
            ],
          ),
        ),
      ),
    );
  }
}
