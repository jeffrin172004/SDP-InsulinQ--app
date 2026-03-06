// lib/models/insulin_log.dart
class InsulinLog {
  final int id;
  final double doseUnits;
  final String deviceId;
  final String source;
  final DateTime timestamp;
  final String notes;

  InsulinLog({
    required this.id,
    required this.doseUnits,
    required this.deviceId,
    required this.source,
    required this.timestamp,
    required this.notes,
  });

  factory InsulinLog.fromJson(Map<String, dynamic> json) => InsulinLog(
    id: json['id'],
    doseUnits: (json['dose_units'] as num).toDouble(),
    deviceId: json['device_id'] ?? '',
    source: json['source'] ?? 'device',
    timestamp: DateTime.parse(json['timestamp']),
    notes: json['notes'] ?? '',
  );
}
