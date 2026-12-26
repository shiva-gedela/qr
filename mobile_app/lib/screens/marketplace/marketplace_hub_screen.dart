import 'package:flutter/material.dart';
import '../../constants.dart';
import 'creator_discovery_screen.dart';
import '../campaigns/campaign_marketplace_screen.dart';
import '../creators/creator_dashboard_screen.dart';
import '../business/advertiser_dashboard_screen.dart';
import '../payouts/earnings_wallet_screen.dart';
import '../auth/role_selector_screen.dart';
import '../notifications/notifications_screen.dart';
import '../settings/settings_screen.dart';

class MarketplaceHubScreen extends StatelessWidget {
  const MarketplaceHubScreen({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('QRouteX Marketplace')),
      body: ListView(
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
              children: const [
                Chip(
                  label: Text('Hyderabad, Telangana · Launch Hub', style: TextStyle(fontSize: 11)),
                  backgroundColor: Colors.white,
                ),
                SizedBox(height: 8),
                Text(
                  'Influencer Marketing &\nBusiness Promotion',
                  style: TextStyle(color: Colors.white, fontSize: 22, fontWeight: FontWeight.bold),
                ),
                SizedBox(height: 6),
                Text(
                  AppConstants.appTagline,
                  style: TextStyle(color: Colors.white70),
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),
          _hubTile(
            context,
            icon: Icons.search,
            color: AppConstants.primaryColor,
            title: 'Explore Creators',
            subtitle: 'Discover Hyderabad influencers by niche, platform & budget',
            page: const CreatorDiscoveryScreen(),
          ),
          _hubTile(
            context,
            icon: Icons.campaign,
            color: AppConstants.secondaryColor,
            title: 'Campaign Marketplace',
            subtitle: 'Browse open brand campaigns & briefs',
            page: const CampaignMarketplaceScreen(),
          ),
          _hubTile(
            context,
            icon: Icons.star_outline,
            color: AppConstants.accentColor,
            title: 'Creator Dashboard',
            subtitle: 'Manage social links, rate cards & portfolio',
            page: const CreatorDashboardScreen(),
          ),
          _hubTile(
            context,
            icon: Icons.storefront,
            color: AppConstants.passvantaBlue,
            title: 'Business Advertiser Hub',
            subtitle: 'Business verification, Starter/Growth/Pro plans & quotas',
            page: const AdvertiserDashboardScreen(),
          ),
          _hubTile(
            context,
            icon: Icons.account_balance_wallet_outlined,
            color: AppConstants.successColor,
            title: 'Creator Earnings & Payouts',
            subtitle: 'Net earnings after 10% commission & payout history',
            page: const EarningsWalletScreen(),
          ),
          _hubTile(
            context,
            icon: Icons.switch_account_outlined,
            color: AppConstants.warningColor,
            title: 'Switch Marketplace Role',
            subtitle: 'Enable Creator, Business Owner, or Event Host mode',
            page: const RoleSelectorScreen(),
          ),
          _hubTile(
            context,
            icon: Icons.notifications_outlined,
            color: AppConstants.primaryColor,
            title: 'Notifications',
            subtitle: 'Collaboration invites, approvals & updates',
            page: const NotificationsScreen(),
          ),
          _hubTile(
            context,
            icon: Icons.settings_outlined,
            color: AppConstants.textMuted,
            title: 'Settings',
            subtitle: 'Dark mode, marketplace role & server URL',
            page: const SettingsScreen(),
          ),
        ],
      ),
    );
  }

  Widget _hubTile(
    BuildContext context, {
    required IconData icon,
    required Color color,
    required String title,
    required String subtitle,
    required Widget page,
  }) {
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: ListTile(
        leading: CircleAvatar(
          backgroundColor: color.withOpacity(0.12),
          child: Icon(icon, color: color),
        ),
        title: Text(title, style: const TextStyle(fontWeight: FontWeight.bold)),
        subtitle: Text(subtitle, style: const TextStyle(fontSize: 12)),
        trailing: const Icon(Icons.chevron_right),
        onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => page)),
      ),
    );
  }
}
