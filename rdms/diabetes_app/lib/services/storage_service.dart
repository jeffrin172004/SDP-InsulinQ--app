// lib/services/storage_service.dart
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class StorageService {
  static const _storage = FlutterSecureStorage();
  static const _tokenKey = 'access_token';
  static const _refreshKey = 'refresh_token';

  static Future<void> saveToken(String token) async =>
      _storage.write(key: _tokenKey, value: token);

  static Future<void> saveRefreshToken(String token) async =>
      _storage.write(key: _refreshKey, value: token);

  static Future<String?> getToken() async =>
      _storage.read(key: _tokenKey);

  static Future<String?> getRefreshToken() async =>
      _storage.read(key: _refreshKey);

  static Future<void> clearAll() async => _storage.deleteAll();
}
