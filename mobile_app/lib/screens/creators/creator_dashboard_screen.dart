import 'package:flutter/material.dart';
import '../../constants.dart';
import '../../models/creator_model.dart';
import '../../services/creator_service.dart';

class CreatorDashboardScreen extends StatefulWidget {
  const CreatorDashboardScreen({Key? key}) : super(key: key);

  @override
  State<CreatorDashboardScreen> createState() => _CreatorDashboardScreenState();
}

class _CreatorDashboardScreenState extends State<CreatorDashboardScreen> {
  bool _loading = true;
  String? _error;
  CreatorProfileModel? _profile;
  Map<String, dynamic> _stats = {};
  Map<String, dynamic>? _subscription;

  @override
  void initState() {
    super.initState();
    _loadDashboard();
  }

  Future<void> _loadDashboard() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final data = await CreatorService.getMyDashboard();
      setState(() {
        _profile = data['profile'] != null ? CreatorProfileModel.fromJson(data['profile']) : null;
        _stats = Map<String, dynamic>.from(data['stats'] ?? {});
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
        title: const Text('Creator Dashboard'),
        actions: [
          IconButton(icon: const Icon(Icons.refresh), onPressed: _loadDashboard),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(child: Padding(padding: const EdgeInsets.all(24), child: Text(_error!)))
              : _profile == null
                  ? const Center(
                      child: Padding(
                        padding: EdgeInsets.all(24),
                        child: Text(
                          'Complete your Creator profile on QRouteX to link social accounts, set rate cards, and receive brand collaborations.',
                          textAlign: TextAlign.center,
                        ),
                      ),
                    )
                  : RefreshIndicator(
                      onRefresh: _loadDashboard,
                      child: ListView(
                        padding: const EdgeInsets.all(16),
                        children: [
                          Container(
                            padding: const EdgeInsets.all(20),
                            decoration: BoxDecoration(
                              gradient: AppConstants.heroGradient,
                              borderRadius: BorderRadius.circular(20),
                            ),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  children: [
                                    Expanded(
                                      child: Text(
                                        _profile!.displayName,
                                        style: const TextStyle(
                                          color: Colors.white,
                                          fontSize: 22,
                                          fontWeight: FontWeight.bold,
                                        ),
                                      ),
                                    ),
                                    if (_profile!.isVerified)
                                      const Chip(
                                        label: Text('Verified'),
                                        backgroundColor: AppConstants.successColor,
                                        labelStyle: TextStyle(color: Colors.white),
                                      ),
                                  ],
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  '${_profile!.city}, ${_profile!.state}',
                                  style: const TextStyle(color: Colors.white70),
                                ),
                                if (_subscription != null) ...[
                                  const SizedBox(height: 8),
                                  Text(
                                    'Plan: ${_subscription!['plan']?['name'] ?? 'Creator'}',
                                    style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w600),
                                  ),
                                ],
                              ],
                            ),
                          ),
                          const SizedBox(height: 16),
                          Row(
                            children: [
                              _statTile('Social Links', '${_stats['social_accounts_count'] ?? 0}'),
                              const SizedBox(width: 8),
                              _statTile('Rate Cards', '${_stats['rate_cards_count'] ?? 0}'),
                              const SizedBox(width: 8),
                              _statTile('Portfolio', '${_stats['portfolio_count'] ?? 0}'),
                            ],
                          ),
                          const SizedBox(height: 20),
                          const Text('Connected Social Accounts', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                          const SizedBox(height: 8),
                          ..._profile!.socialAccounts.map(
                            (acc) => Card(
                              child: ListTile(
                                title: Text('${acc.platformDisplay} · ${acc.handle}'),
                                subtitle: Text(
                                  acc.followersCount != null
                                      ? '${acc.followersCount} followers'
                                      : 'Followers not entered',
                                ),
                                trailing: Chip(
                                  label: Text(acc.isApiVerified ? 'Verified API' : 'Self-Reported', style: const TextStyle(fontSize: 11)),
                                ),
                              ),
                            ),
                          ),
                          const SizedBox(height: 16),
                          const Text('Promotional Rate Card', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                          const SizedBox(height: 8),
                          ..._profile!.rateCards.map(
                            (card) => Card(
                              child: ListTile(
                                title: Text(card.displayTitle),
                                subtitle: Text('${card.turnaroundDays} day delivery'),
                                trailing: Text(
                                  '₹${card.price.toStringAsFixed(0)}',
                                  style: const TextStyle(fontWeight: FontWeight.bold, color: AppConstants.successColor),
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
