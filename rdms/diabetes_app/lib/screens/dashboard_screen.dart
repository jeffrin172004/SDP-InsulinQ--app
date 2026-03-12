// lib/screens/dashboard_screen.dart
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/auth_provider.dart';
import '../providers/glucose_provider.dart';
import '../models/cgm_reading.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});
  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<GlucoseProvider>().loadDashboardData();
    });
  }

  Color _glucoseColor(double? val) {
    if (val == null) return Colors.grey;
    if (val < 70)   return const Color(0xFFC0392B);
    if (val > 180)  return const Color(0xFFE67E22);
    return const Color(0xFF1E8449);
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    return Scaffold(
      appBar: AppBar(
        title: const Text('My Glucose', style: TextStyle(fontWeight: FontWeight.w700)),
        actions: [
          IconButton(icon: const Icon(Icons.notifications_outlined), onPressed: () => Navigator.pushNamed(context, '/alerts')),
          IconButton(icon: const Icon(Icons.logout), onPressed: () async {
            await auth.logout();
            if (mounted) Navigator.pushReplacementNamed(context, '/login');
          }),
        ],
      ),
      body: Consumer<GlucoseProvider>(
        builder: (context, provider, child) {
          if (provider.isLoading) {
            return const Center(child: CircularProgressIndicator());
          }
          final reading = provider.latestReading;
          return RefreshIndicator(
            onRefresh: provider.loadDashboardData,
            child: ListView(
              padding: const EdgeInsets.all(16),
              children: [
                // ── Glucose Card ──────────────────────────────
                Container(
                  decoration: BoxDecoration(
                    color: _glucoseColor(reading?.glucoseValue),
                    borderRadius: BorderRadius.circular(20),
                    boxShadow: [BoxShadow(color: Colors.black.withOpacity(0.12), blurRadius: 12, offset: const Offset(0, 4))],
                  ),
                  padding: const EdgeInsets.all(28),
                  child: Column(children: [
                    const Text('Current Glucose', style: TextStyle(color: Colors.white70, fontSize: 15)),
                    const SizedBox(height: 6),
                    Text(
                      reading != null ? reading.glucoseValue.toStringAsFixed(0) : '--',
                      style: const TextStyle(color: Colors.white, fontSize: 72, fontWeight: FontWeight.w900, height: 1),
                    ),
                    const Text('mg/dL', style: TextStyle(color: Colors.white60, fontSize: 18)),
                    const SizedBox(height: 8),
                    if (reading != null)
                      Text(reading.trendArrow, style: const TextStyle(color: Colors.white, fontSize: 32)),
                  ]),
                ),
                const SizedBox(height: 14),

                // ── Alert Banner ──────────────────────────────
                if (reading != null && (reading.isHypo || reading.isHyper))
                  Container(
                    margin: const EdgeInsets.only(bottom: 12),
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                    decoration: BoxDecoration(
                      color: reading.isHypo ? Colors.red.shade50 : Colors.orange.shade50,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: reading.isHypo ? Colors.red.shade200 : Colors.orange.shade200),
                    ),
                    child: Row(children: [
                      Icon(Icons.warning_rounded, color: reading.isHypo ? Colors.red : Colors.orange),
                      const SizedBox(width: 10),
                      Expanded(child: Text(
                        reading.isHypo ? 'LOW GLUCOSE — Take action immediately!' : 'HIGH GLUCOSE — Consider corrective dose',
                        style: TextStyle(
                          fontWeight: FontWeight.w700,
                          color: reading.isHypo ? Colors.red.shade800 : Colors.orange.shade800,
                        ),
                      )),
                    ]),
                  ),

                // ── Unread alerts badge ───────────────────────
                if (provider.alerts.isNotEmpty)
                  Container(
                    margin: const EdgeInsets.only(bottom: 12),
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    decoration: BoxDecoration(color: Colors.red.shade50, borderRadius: BorderRadius.circular(10)),
                    child: Row(children: [
                      const Icon(Icons.circle_notifications, color: Colors.red, size: 18),
                      const SizedBox(width: 8),
                      Text('${provider.alerts.length} unresolved alert${provider.alerts.length == 1 ? '' : 's'}',
                        style: const TextStyle(color: Colors.red, fontWeight: FontWeight.w600)),
                      const Spacer(),
                      TextButton(onPressed: () => Navigator.pushNamed(context, '/alerts'), child: const Text('View')),
                    ]),
                  ),

                // ── Quick Navigation ──────────────────────────
                GridView.count(
                  crossAxisCount: 2,
                  shrinkWrap: true,
                  physics: const NeverScrollableScrollPhysics(),
                  mainAxisSpacing: 12,
                  crossAxisSpacing: 12,
                  childAspectRatio: 1.7,
                  children: [
                    _navCard(context, 'Glucose Graph', Icons.show_chart, '/glucose', const Color(0xFF2E86C1)),
                    _navCard(context, 'Insulin Logs', Icons.medication, '/insulin', const Color(0xFF1E8449)),
                    _navCard(context, 'Alerts', Icons.notifications, '/alerts', const Color(0xFFE67E22)),
                    _navCard(context, 'Doctor Notes', Icons.note_alt_outlined, '/notes', const Color(0xFF8E44AD)),
                  ],
                ),
              ],
            ),
          );
        },
      ),
    );
  }

  Widget _navCard(BuildContext ctx, String label, IconData icon, String route, Color color) {
    final isDark = Theme.of(ctx).brightness == Brightness.dark;
    return GestureDetector(
      onTap: () => Navigator.pushNamed(ctx, route),
      child: Container(
        decoration: BoxDecoration(
          color: isDark ? const Color(0xFF1E1E1E) : Colors.white,
          borderRadius: BorderRadius.circular(14),
          border: isDark ? Border.all(color: color.withOpacity(0.3), width: 1.5) : null,
          boxShadow: [
            BoxShadow(
              color: isDark ? color.withOpacity(0.15) : Colors.black.withOpacity(0.06),
              blurRadius: 8,
              offset: const Offset(0, 2),
            )
          ],
        ),
        child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
          Icon(icon, color: color, size: 30),
          const SizedBox(height: 6),
          Text(
            label,
            style: TextStyle(
              fontWeight: FontWeight.w600,
              fontSize: 13,
              color: isDark ? Colors.white.withOpacity(0.9) : Colors.black87,
            ),
          ),
        ]),
      ),
    );
  }
}
