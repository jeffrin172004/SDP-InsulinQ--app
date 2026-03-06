// lib/providers/auth_provider.dart
import 'package:flutter/material.dart';
import '../services/api_service.dart';
import '../services/storage_service.dart';
import '../models/user.dart';

class AuthProvider extends ChangeNotifier {
  User? _user;
  bool _isLoading = false;
  String? _error;

  User? get user => _user;
  bool get isLoading => _isLoading;
  bool get isAuthenticated => _user != null;
  String? get error => _error;

  void _setLoading(bool v) { _isLoading = v; notifyListeners(); }

  Future<bool> login(String email, String password) async {
    _setLoading(true);
    _error = null;
    try {
      final data = await ApiService.post(
        '/auth/login/',
        {'email': email.trim(), 'password': password},
        auth: false,
      );
      await StorageService.saveToken(data['access']);
      await StorageService.saveRefreshToken(data['refresh']);
      _user = User.fromJson(data['user']);
      notifyListeners();
      return true;
    } on ApiException {
      _error = 'Invalid email or password';
      notifyListeners();
      return false;
    } catch (e) {
      _error = 'Network error. Check your connection.';
      notifyListeners();
      return false;
    } finally {
      _setLoading(false);
    }
  }

  Future<bool> register(String name, String email, String password) async {
    _setLoading(true);
    _error = null;
    try {
      final data = await ApiService.post(
        '/auth/register/',
        {'name': name.trim(), 'email': email.trim(), 'password': password, 'role': 'patient'},
        auth: false,
      );
      await StorageService.saveToken(data['access']);
      await StorageService.saveRefreshToken(data['refresh']);
      _user = User.fromJson(data['user']);
      notifyListeners();
      return true;
    } on ApiException catch (e) {
      _error = 'Registration failed: ${e.body}';
      notifyListeners();
      return false;
    } finally {
      _setLoading(false);
    }
  }

  Future<void> logout() async {
    await StorageService.clearAll();
    _user = null;
    notifyListeners();
  }
}
