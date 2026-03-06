// lib/models/cgm_reading.dart
class CGMReading {
  final int id;
  final double glucoseValue;
  final String trend;
  final DateTime timestamp;
  final String source;

  CGMReading({
    required this.id,
    required this.glucoseValue,
    required this.trend,
    required this.timestamp,
    required this.source,
  });

  factory CGMReading.fromJson(Map<String, dynamic> json) => CGMReading(
    id: json['id'],
    glucoseValue: (json['glucose_value'] as num).toDouble(),
    trend: json['trend'] ?? 'stable',
    timestamp: DateTime.parse(json['timestamp']),
    source: json['source'] ?? 'simulated',
  );

  bool get isHypo => glucoseValue < 70;
  bool get isHyper => glucoseValue > 180;
  bool get isInRange => glucoseValue >= 70 && glucoseValue <= 180;

  String get trendArrow {
    switch (trend) {
      case 'rising_fast': return '↑↑';
      case 'rising':      return '↑';
      case 'falling':     return '↓';
      case 'falling_fast':return '↓↓';
      default:            return '→';
    }
  }
}
