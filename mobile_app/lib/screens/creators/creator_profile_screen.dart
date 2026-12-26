import 'package:flutter/material.dart';
import '../../models/creator_model.dart';
import '../../theme/design_tokens.dart';

class CreatorProfileScreen extends StatelessWidget {
  final CreatorProfileModel creator;

  const CreatorProfileScreen({super.key, required this.creator});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(creator.displayName)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(gradient: QrxTokens.heroGradient, borderRadius: BorderRadius.circular(20)),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: Text(creator.displayName, style: const TextStyle(color: Colors.white, fontSize: 22, fontWeight: FontWeight.bold)),
                    ),
                    if (creator.isVerified)
                      const Icon(Icons.verified, color: QrxTokens.emerald),
                  ],
                ),
                const SizedBox(height: 6),
                Text('${creator.city}, ${creator.state}', style: const TextStyle(color: Colors.white70)),
                if (creator.tagline.isNotEmpty) ...[
                  const SizedBox(height: 8),
                  Text(creator.tagline, style: const TextStyle(color: Colors.white)),
                ],
              ],
            ),
          ),
          if (creator.bio.isNotEmpty) ...[
            const SizedBox(height: 16),
            const Text('About', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
            const SizedBox(height: 6),
            Text(creator.bio),
          ],
          const SizedBox(height: 16),
          const Text('Social Accounts', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          ...creator.socialAccounts.map(
            (s) => Card(
              child: ListTile(
                title: Text('${s.platformDisplay} · ${s.handle}'),
                subtitle: Text(s.followersCount != null ? '${s.followersCount} followers' : 'Followers not listed'),
                trailing: Chip(label: Text(s.isApiVerified ? 'Verified API' : 'Self-Reported', style: const TextStyle(fontSize: 11))),
              ),
            ),
          ),
          const SizedBox(height: 16),
          const Text('Promotional Rate Card', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          if (creator.rateCards.isEmpty)
            const Text('Contact creator for custom pricing.', style: TextStyle(color: QrxTokens.muted))
          else
            ...creator.rateCards.map(
              (r) => Card(
                child: ListTile(
                  title: Text(r.displayTitle),
                  subtitle: Text('${r.turnaroundDays} day delivery · ${r.revisionsIncluded} revision(s)'),
                  trailing: Text('₹${r.price.toStringAsFixed(0)}', style: const TextStyle(fontWeight: FontWeight.bold, color: QrxTokens.emerald)),
                ),
              ),
            ),
        ],
      ),
    );
  }
}
