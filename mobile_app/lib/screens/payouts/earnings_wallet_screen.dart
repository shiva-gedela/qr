import 'package:flutter/material.dart';
import '../../constants.dart';
import '../../services/payment_service.dart';

class EarningsWalletScreen extends StatefulWidget {
  const EarningsWalletScreen({Key? key}) : super(key: key);

  @override
  State<EarningsWalletScreen> createState() => _EarningsWalletScreenState();
}

class _EarningsWalletScreenState extends State<EarningsWalletScreen> {
  bool _loading = true;
  String? _error;
  Map<String, dynamic> _data = {};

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
      final res = await PaymentService.getCreatorEarnings();
      setState(() {
        _data = res;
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
    final payouts = List<dynamic>.from(_data['payouts'] ?? []);
    return Scaffold(
      appBar: AppBar(
        title: const Text('Creator Earnings & Payouts'),
        actions: [IconButton(icon: const Icon(Icons.refresh), onPressed: _load)],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(child: Padding(padding: const EdgeInsets.all(24), child: Text(_error!)))
              : ListView(
                  padding: const EdgeInsets.all(16),
                  children: [
                    Container(
                      padding: const EdgeInsets.all(20),
                      decoration: BoxDecoration(
                        gradient: AppConstants.primaryGradient,
                        borderRadius: BorderRadius.circular(20),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text('Net Eligible Earnings (after 10% commission)', style: TextStyle(color: Colors.white70, fontSize: 12)),
                          const SizedBox(height: 6),
                          Text(
                            '₹${_data['net_earnings_eligible'] ?? '0.00'}',
                            style: const TextStyle(color: Colors.white, fontSize: 28, fontWeight: FontWeight.bold),
                          ),
                          const SizedBox(height: 12),
                          Text(
                            'Paid: ₹${_data['total_paid'] ?? '0.00'}  ·  Pending: ₹${_data['pending_payouts'] ?? '0.00'}',
                            style: const TextStyle(color: Colors.white),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 12),
                    const Card(
                      child: Padding(
                        padding: EdgeInsets.all(12),
                        child: Text(
                          'Note: Campaign payouts follow approved deliverable milestones via supported payment gateway references. QRouteX does not store card/UPI PIN credentials or claim regulated escrow status.',
                          style: TextStyle(fontSize: 11, color: AppConstants.textMuted),
                        ),
                      ),
                    ),
                    const SizedBox(height: 16),
                    const Text('Payout History', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                    const SizedBox(height: 8),
                    if (payouts.isEmpty)
                      const Card(child: Padding(padding: EdgeInsets.all(16), child: Text('No payouts recorded yet.')))
                    else
                      ...payouts.map(
                        (p) => Card(
                          child: ListTile(
                            title: Text(p['campaign_title'] ?? 'Campaign Payout'),
                            subtitle: Text(p['status_display'] ?? p['status'] ?? ''),
                            trailing: Text('₹${p['amount'] ?? '0.00'}', style: const TextStyle(fontWeight: FontWeight.bold)),
                          ),
                        ),
                      ),
                  ],
                ),
    );
  }
}
