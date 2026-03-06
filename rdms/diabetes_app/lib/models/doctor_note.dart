// lib/models/doctor_note.dart
class DoctorNote {
  final int id;
  final String doctorName;
  final String noteText;
  final DateTime timestamp;

  DoctorNote({
    required this.id,
    required this.doctorName,
    required this.noteText,
    required this.timestamp,
  });

  factory DoctorNote.fromJson(Map<String, dynamic> json) => DoctorNote(
    id: json['id'],
    doctorName: json['doctor_name'] ?? 'Doctor',
    noteText: json['note_text'],
    timestamp: DateTime.parse(json['timestamp']),
  );
}
