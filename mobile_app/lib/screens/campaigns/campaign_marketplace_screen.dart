import 'package:flutter/material.dart';
import '../../constants.dart';
import '../../services/campaign_service.dart';
import 'campaign_detail_screen.dart';

class CampaignMarketplaceScreen extends StatefulWidget {
  const CampaignMarketplaceScreen({Key? key}) : super(key: key);

  @override
  State<CampaignMarketplaceScreen> createState() => _CampaignMarketplaceScreenState();
}

class _CampaignMarketplaceScreenState extends State<CampaignMarketplaceScreen> {
  bool _loading = true;
  String? _error;
  List<dynamic> _campaigns = [];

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
      final list = await CampaignService.getMarketplaceCampaigns(city: 'Hyderabad');
      setState(() {
        _campaigns = list;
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
      appBar: AppBar(title: const Text('Campaign Marketplace')),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(child: Text(_error!))
              : RefreshIndicator(
                  onRefresh: _load,
                  child: ListView.builder(
                    padding: const EdgeInsets.all(12),
                    itemCount: _campaigns.length,
                    itemBuilder: (context, idx) {
                      final c = _campaigns[idx];
                      return Card(
                        margin: const EdgeInsets.only(bottom: 12),
                        child: ListTile(
                          title: Text(c['title'] ?? '', style: const TextStyle(fontWeight: FontWeight.bold)),
                          subtitle: Text('${c['business_name'] ?? ''} · ${c['platform_display'] ?? ''} · ${c['target_location'] ?? ''}'),
                          trailing: Text(
                            '₹${c['budget'] ?? ''}',
                            style: const TextStyle(fontWeight: FontWeight.bold, color: AppConstants.successColor),
                          ),
                          onTap: () => Navigator.of(context).push(
                            MaterialPageRoute(builder: (_) => CampaignDetailScreen(campaign: Map<String, dynamic>.from(c))),
                          ),
                        ),
                      );
                    },
                  ),
                ),
    );
  }
}
