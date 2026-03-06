// lib/providers/glucose_provider.dart
import 'package:flutter/material.dart';
import '../services/api_service.dart';
import '../models/cgm_reading.dart';
import '../models/alert.dart';
import '../models/doctor_note.dart';

class GlucoseProvider extends ChangeNotifier {
  CGMReading? _latestReading;
  List<CGMReading> _readings24h = [];
  List<CGMReading> _readings7d = [];
  List<Alert> _alerts = [];
  List<DoctorNote> _notes = [];
  bool _isLoading = false;
  String? _error;

  CGMReading? get latestReading => _latestReading;
  List<CGMReading> get readings24h => _readings24h;
  List<CGMReading> get readings7d => _readings7d;
  List<Alert> get alerts => _alerts;
  List<DoctorNote> get notes => _notes;
  bool get isLoading => _isLoading;
  String? get error => _error;

  /// Fetch everything needed for the dashboard
  Future<void> loadDashboardData() async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      final results = await Future.wait([
        ApiService.get('/patient/cgm/latest/').catchError((_) => null),
        ApiService.get('/patient/alerts/'),
        ApiService.get('/patient/notes/'),
      ]);

      if (results[0] != null) {
        _latestReading = CGMReading.fromJson(results[0] as Map<String, dynamic>);
      }
      _alerts = (results[1] as List).map((j) => Alert.fromJson(j)).toList();
      _notes = (results[2] as List).map((j) => DoctorNote.fromJson(j)).toList();
    } catch (e) {
      _error = 'Failed to load data. Pull to refresh.';
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> loadGraphData({String period = '24h'}) async {
    try {
      final data = await ApiService.get('/patient/cgm/?period=$period');
      final readings = (data as List).map((j) => CGMReading.fromJson(j)).toList();
      if (period == '7d') {
        _readings7d = readings;
      } else {
        _readings24h = readings;
      }
      notifyListeners();
    } catch (e) {
      _error = 'Failed to load graph data.';
      notifyListeners();
    }
  }
}
