// lib/screens/doctor_notes_screen.dart
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../services/api_service.dart';

class DoctorNotesScreen extends StatefulWidget {
  const DoctorNotesScreen({super.key});
  @override
  State<DoctorNotesScreen> createState() => _DoctorNotesScreenState();
}

class _DoctorNotesScreenState extends State<DoctorNotesScreen> {
  List<dynamic> _notes = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final data = await ApiService.get('/patient/notes/');
      setState(() {
        _notes = data as List;
        _loading = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("Doctor's Notes")),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _load,
              child: _notes.isEmpty
                  ? const Center(
                      child: Column(mainAxisSize: MainAxisSize.min, children: [
                        Icon(Icons.note_alt_outlined, size: 56, color: Colors.grey),
                        SizedBox(height: 12),
                        Text('No notes from your doctor yet.', style: TextStyle(color: Colors.grey)),
                      ]),
                    )
                  : ListView.builder(
                      padding: const EdgeInsets.all(12),
                      itemCount: _notes.length,
                      itemBuilder: (_, i) {
                        final n = _notes[i];
                        final ts = DateTime.parse(n['timestamp']);
                        return Card(
                          margin: const EdgeInsets.only(bottom: 12),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(14),
                            side: const BorderSide(color: Color(0xFFD6E4F0)),
                          ),
                          child: Padding(
                            padding: const EdgeInsets.all(16),
                            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                              Row(children: [
                                CircleAvatar(
                                  radius: 16,
                                  backgroundColor: const Color(0xFF1F4E79).withOpacity(0.12),
                                  child: const Icon(Icons.person, size: 18, color: Color(0xFF1F4E79)),
                                ),
                                const SizedBox(width: 10),
                                Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                                  Text('Dr. ${n['doctor_name']}', style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14, color: Color(0xFF1F4E79))),
                                  Text(DateFormat('MMM d, yyyy  HH:mm').format(ts), style: const TextStyle(fontSize: 11, color: Colors.grey)),
                                ])),
                              ]),
                              const SizedBox(height: 12),
                              Text(n['note_text'], style: const TextStyle(fontSize: 14, height: 1.5, color: Color(0xFF2C3E50))),
                            ]),
                          ),
                        );
                      },
                    ),
            ),
    );
  }
}
