import 'package:flutter/material.dart';
import '../../constants.dart';
import '../marketplace/marketplace_hub_screen.dart';

class MarketplaceOnboardingScreen extends StatefulWidget {
  const MarketplaceOnboardingScreen({Key? key}) : super(key: key);

  @override
  State<MarketplaceOnboardingScreen> createState() => _MarketplaceOnboardingScreenState();
}

class _MarketplaceOnboardingScreenState extends State<MarketplaceOnboardingScreen> {
  final _ctrl = PageController();
  int _page = 0;

  final List<Map<String, String>> _slides = const [
    {
      'title': 'Scan. Navigate. Arrive.',
      'body': 'Smart event QR invitations, GPS navigation, guest photo walls, and digital business cards — all preserved in one app.',
    },
    {
      'title': 'Connect Creators & Brands',
      'body': 'Launching in Hyderabad, Telangana. Discover local influencers by niche, city, platform, and transparent rate cards.',
    },
    {
      'title': 'Grow with Campaigns',
      'body': 'Launch campaigns, agree on deliverables, track milestone payments securely, and collect verified reviews.',
    },
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            Expanded(
              child: PageView.builder(
                controller: _ctrl,
                onPageChanged: (i) => setState(() => _page = i),
                itemCount: _slides.length,
                itemBuilder: (context, idx) => Padding(
                  padding: const EdgeInsets.all(32),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      const Icon(Icons.auto_awesome, size: 72, color: AppConstants.primaryColor),
                      const SizedBox(height: 24),
                      Text(
                        _slides[idx]['title']!,
                        style: const TextStyle(fontSize: 26, fontWeight: FontWeight.bold),
                        textAlign: TextAlign.center,
                      ),
                      const SizedBox(height: 12),
                      Text(
                        _slides[idx]['body']!,
                        style: const TextStyle(fontSize: 15, color: AppConstants.textMuted),
                        textAlign: TextAlign.center,
                      ),
                    ],
                  ),
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.all(24),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text('${_page + 1} / ${_slides.length}', style: const TextStyle(color: AppConstants.textMuted)),
                  ElevatedButton(
                    onPressed: () {
                      if (_page < _slides.length - 1) {
                        _ctrl.nextPage(duration: const Duration(milliseconds: 250), curve: Curves.easeOut);
                      } else {
                        Navigator.of(context).pushReplacement(
                          MaterialPageRoute(builder: (_) => const MarketplaceHubScreen()),
                        );
                      }
                    },
                    child: Text(_page < _slides.length - 1 ? 'Next' : 'Open Marketplace'),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
