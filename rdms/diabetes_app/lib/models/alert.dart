// lib/models/alert.dart
class Alert {
  final int id;
  final String alertType;
  final String message;
  final DateTime timestamp;
  final bool resolved;

  Alert({
    required this.id,
    required this.alertType,
    required this.message,
    required this.timestamp,
    required this.resolved,
  });

  factory Alert.fromJson(Map<String, dynamic> json) => Alert(
    id: json['id'],
    alertType: json['alert_type'],
    message: json['message'],
    timestamp: DateTime.parse(json['timestamp']),
    resolved: json['resolved'] ?? false,
  );

  bool get isHypo => alertType == 'hypo';
  bool get isHyper => alertType == 'hyper';
}
