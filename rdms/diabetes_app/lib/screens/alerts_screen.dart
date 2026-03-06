// lib/screens/alerts_screen.dart
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../services/api_service.dart';
import '../models/alert.dart';

class AlertsScreen extends StatefulWidget {
  const AlertsScreen({super.key});
  @override
  State<AlertsScreen> createState() => _AlertsScreenState();
}

class _AlertsScreenState extends State<AlertsScreen> {
  List<Alert> _alerts = [];
  bool _loading = true;

  @override
  void initState() { super.initState(); _load(); }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final data = await ApiService.get('/patient/alerts/');
      setState(() {
        _alerts = (data as List).map((j) => Alert.fromJson(j)).toList();
        _loading = false;
      });
    } catch (_) { setState(() => _loading = false); }
  }

  Color _alertColor(Alert a) => a.isHypo ? Colors.red : Colors.orange;
  IconData _alertIcon(Alert a) => a.isHypo ? Icons.arrow_downward_rounded : Icons.arrow_upward_rounded;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('Alerts (${_alerts.length})')),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _load,
              child: _alerts.isEmpty
                  ? const Center(
                      child: Column(mainAxisSize: MainAxisSize.min, children: [
                        Icon(Icons.check_circle_outline, size: 56, color: Color(0xFF1E8449)),
                        SizedBox(height: 12),
                        Text('No active alerts', style: TextStyle(fontSize: 16, color: Colors.grey)),
                      ]),
                    )
                  : ListView.builder(
                      padding: const EdgeInsets.all(12),
                      itemCount: _alerts.length,
                      itemBuilder: (_, i) {
                        final a = _alerts[i];
                        final color = _alertColor(a);
                        return Card(
                          margin: const EdgeInsets.only(bottom: 10),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(12),
                            side: BorderSide(color: color.withOpacity(0.3)),
                          ),
                          child: ListTile(
                            contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                            leading: CircleAvatar(
                              backgroundColor: color.withOpacity(0.15),
                              child: Icon(_alertIcon(a), color: color),
                            ),
                            title: Text(
                              a.isHypo ? 'Hypoglycemia' : 'Hyperglycemia',
                              style: TextStyle(fontWeight: FontWeight.w700, color: color),
                            ),
                            subtitle: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                              const SizedBox(height: 4),
                              Text(a.message, style: const TextStyle(fontSize: 13)),
                              const SizedBox(height: 2),
                              Text(DateFormat('MMM d, HH:mm').format(a.timestamp), style: const TextStyle(fontSize: 11, color: Colors.grey)),
                            ]),
                          ),
                        );
                      },
                    ),
            ),
    );
  }
}


