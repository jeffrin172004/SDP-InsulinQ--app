// lib/screens/insulin_log_screen.dart
import 'package:flutter/material.dart';
import '../services/api_service.dart';
import '../models/insulin_log.dart';
import 'package:intl/intl.dart';

class InsulinLogScreen extends StatefulWidget {
  const InsulinLogScreen({super.key});
  @override
  State<InsulinLogScreen> createState() => _InsulinLogScreenState();
}

class _InsulinLogScreenState extends State<InsulinLogScreen> {
  List<InsulinLog> _logs = [];
  bool _loading = true;
  final _doseCtrl = TextEditingController();

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final data = await ApiService.get('/patient/insulin/');
      setState(() {
        _logs = (data as List).map((j) => InsulinLog.fromJson(j)).toList();
        _loading = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  Future<void> _addManual() async {
    final dose = double.tryParse(_doseCtrl.text);
    if (dose == null || dose <= 0) return;
    try {
      await ApiService.post('/patient/insulin/', {'dose_units': dose});
      _doseCtrl.clear();
      if (mounted) Navigator.pop(context);
      _load();
    } catch (_) {}
  }

  void _showAddDialog() {
    showDialog(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Log Manual Injection'),
        content: TextField(
          controller: _doseCtrl,
          keyboardType: const TextInputType.numberWithOptions(decimal: true),
          decoration: const InputDecoration(labelText: 'Dose (units)', suffixText: 'u'),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: const Text('Cancel')),
          ElevatedButton(onPressed: _addManual, child: const Text('Save')),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Insulin Logs')),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _showAddDialog,
        icon: const Icon(Icons.add),
        label: const Text('Manual Entry'),
        backgroundColor: const Color(0xFF1E8449),
        foregroundColor: Colors.white,
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _load,
              child: _logs.isEmpty
                  ? const Center(child: Text('No insulin logs yet.'))
                  : ListView.builder(
                      padding: const EdgeInsets.all(12),
                      itemCount: _logs.length,
                      itemBuilder: (_, i) {
                        final log = _logs[i];
                        return Card(
                          margin: const EdgeInsets.only(bottom: 10),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                          child: ListTile(
                            leading: CircleAvatar(
                              backgroundColor: log.source == 'device'
                                  ? const Color(0xFF2E86C1)
                                  : const Color(0xFF1E8449),
                              child: const Icon(Icons.medication, color: Colors.white, size: 20),
                            ),
                            title: Text('${log.doseUnits} units', style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16)),
                            subtitle: Text(DateFormat('MMM d, HH:mm').format(log.timestamp)),
                            trailing: Container(
                              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                              decoration: BoxDecoration(
                                color: log.source == 'device' ? const Color(0xFFD6E4F0) : const Color(0xFFD5F5E3),
                                borderRadius: BorderRadius.circular(20),
                              ),
                              child: Text(log.source, style: TextStyle(fontSize: 11, color: log.source == 'device' ? const Color(0xFF1F4E79) : const Color(0xFF1E8449), fontWeight: FontWeight.w600)),
                            ),
                          ),
                        );
                      },
                    ),
            ),
    );
  }
}
