import 'package:flutter/material.dart';
import '../../theme/design_tokens.dart';

class CampaignDetailScreen extends StatelessWidget {
  final Map<String, dynamic> campaign;

  const CampaignDetailScreen({super.key, required this.campaign});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(campaign['title'] ?? 'Campaign')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(gradient: QrxTokens.brandGradient, borderRadius: BorderRadius.circular(20)),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(campaign['title'] ?? '', style: const TextStyle(color: Colors.white, fontSize: 22, fontWeight: FontWeight.bold)),
                const SizedBox(height: 6),
                Text(
                  '${campaign['business_name'] ?? ''} · ${campaign['target_location'] ?? ''}',
                  style: const TextStyle(color: Colors.white70),
                ),
                const SizedBox(height: 10),
                Text(
                  'Budget: ₹${campaign['budget'] ?? '0'}',
                  style: const TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.bold),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          const Text('Campaign Brief', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
          const SizedBox(height: 6),
          Text(campaign['description'] ?? 'No description provided.'),
          if ((campaign['deliverables'] ?? '').toString().isNotEmpty) ...[
            const SizedBox(height: 16),
            const Text('Deliverables', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
            const SizedBox(height: 6),
            Text(campaign['deliverables'].toString()),
          ],
          if (campaign['disclosure_required'] == true) ...[
            const SizedBox(height: 16),
            const Card(
              child: Padding(
                padding: EdgeInsets.all(12),
                child: Text('Sponsored content disclosure (#ad / Paid Partnership) is required per ASCI guidelines.', style: TextStyle(fontSize: 12)),
              ),
            ),
          ],
        ],
      ),
    );
  }
}
