import 'package:flutter/material.dart';
import '../../constants.dart';
import '../../models/creator_model.dart';
import '../../services/marketplace_service.dart';
import '../creators/creator_profile_screen.dart';

class CreatorDiscoveryScreen extends StatefulWidget {
  const CreatorDiscoveryScreen({Key? key}) : super(key: key);

  @override
  State<CreatorDiscoveryScreen> createState() => _CreatorDiscoveryScreenState();
}

class _CreatorDiscoveryScreenState extends State<CreatorDiscoveryScreen> {
  final _searchCtrl = TextEditingController();
  bool _loading = true;
  String? _error;
  String _platform = '';
  bool _verifiedOnly = false;
  List<CreatorProfileModel> _creators = [];

  @override
  void initState() {
    super.initState();
    _fetch();
  }

  Future<void> _fetch() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final list = await MarketplaceService.searchCreators(
        query: _searchCtrl.text,
        city: 'Hyderabad',
        platform: _platform,
        verifiedOnly: _verifiedOnly,
      );
      setState(() {
        _creators = list;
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
      appBar: AppBar(title: const Text('Explore Creators · Hyderabad')),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(12),
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _searchCtrl,
                    decoration: const InputDecoration(
                      hintText: 'Search food, tech, fashion creators...',
                      prefixIcon: Icon(Icons.search),
                      border: OutlineInputBorder(),
                      isDense: true,
                    ),
                    onSubmitted: (_) => _fetch(),
                  ),
                ),
                const SizedBox(width: 8),
                IconButton(
                  icon: Icon(_verifiedOnly ? Icons.verified : Icons.verified_outlined, color: AppConstants.successColor),
                  tooltip: 'Verified only',
                  onPressed: () {
                    setState(() => _verifiedOnly = !_verifiedOnly);
                    _fetch();
                  },
                ),
              ],
            ),
          ),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: 12),
            child: Row(
              children: [
                for (final p in [
                  {'label': 'All', 'val': ''},
                  {'label': 'Instagram', 'val': 'instagram'},
                  {'label': 'YouTube', 'val': 'youtube'},
                  {'label': 'Facebook', 'val': 'facebook'},
                  {'label': 'X', 'val': 'x'},
                ])
                  Padding(
                    padding: const EdgeInsets.only(right: 8),
                    child: ChoiceChip(
                      label: Text(p['label']!),
                      selected: _platform == p['val'],
                      onSelected: (_) {
                        setState(() => _platform = p['val']!);
                        _fetch();
                      },
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 8),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : _error != null
                    ? Center(child: Text(_error!))
                    : ListView.builder(
                        padding: const EdgeInsets.all(12),
                        itemCount: _creators.length,
                        itemBuilder: (context, idx) {
                          final c = _creators[idx];
                          return Card(
                            margin: const EdgeInsets.only(bottom: 12),
                            child: ListTile(
                              title: Row(
                                children: [
                                  Expanded(child: Text(c.displayName, style: const TextStyle(fontWeight: FontWeight.bold))),
                                  if (c.isVerified)
                                    const Icon(Icons.verified, color: AppConstants.successColor, size: 18),
                                ],
                              ),
                              subtitle: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  if (c.tagline.isNotEmpty) Text(c.tagline, maxLines: 2, overflow: TextOverflow.ellipsis),
                                  const SizedBox(height: 4),
                                  Text(
                                    '${c.city} · ${c.totalReportedFollowers} reported followers',
                                    style: const TextStyle(fontSize: 12, color: AppConstants.textMuted),
                                  ),
                                ],
                              ),
                              trailing: Text(
                                c.startingPrice != null ? 'From ₹${c.startingPrice!.toStringAsFixed(0)}' : 'Custom',
                                style: const TextStyle(fontWeight: FontWeight.bold, color: AppConstants.successColor),
                              ),
                              onTap: () => Navigator.of(context).push(
                                MaterialPageRoute(builder: (_) => CreatorProfileScreen(creator: c)),
                              ),
                            ),
                          );
                        },
                      ),
          ),
        ],
      ),
    );
  }
}
