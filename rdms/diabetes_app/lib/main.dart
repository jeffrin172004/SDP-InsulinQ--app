// lib/main.dart
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'providers/auth_provider.dart';
import 'providers/glucose_provider.dart';
import 'screens/login_screen.dart';
import 'screens/register_screen.dart';
import 'screens/dashboard_screen.dart';
import 'screens/glucose_graph_screen.dart';
import 'screens/insulin_log_screen.dart';
import 'screens/alerts_screen.dart';
import 'screens/doctor_notes_screen.dart';

void main() {
  runApp(const RDMSApp());
}

class RDMSApp extends StatelessWidget {
  const RDMSApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => AuthProvider()),
        ChangeNotifierProvider(create: (_) => GlucoseProvider()),
      ],
      child: MaterialApp(
        title: 'Diabetes Monitor',
        debugShowCheckedModeBanner: false,
        themeMode: ThemeMode.dark,
        darkTheme: ThemeData(
          colorScheme: ColorScheme.fromSeed(
            seedColor: const Color(0xFF1F4E79),
            brightness: Brightness.dark,
          ),
          useMaterial3: true,
          fontFamily: 'Roboto',
          scaffoldBackgroundColor: const Color(0xFF121212),
          appBarTheme: const AppBarTheme(
            backgroundColor: Color(0xFF1F4E79),
            foregroundColor: Colors.white,
            elevation: 0,
          ),
        ),
        initialRoute: '/login',
        routes: {
          '/login':    (_) => const LoginScreen(),
          '/register': (_) => const RegisterScreen(),
          '/dashboard':(_) => const DashboardScreen(),
          '/glucose':  (_) => const GlucoseGraphScreen(),
          '/insulin':  (_) => const InsulinLogScreen(),
          '/alerts':   (_) => const AlertsScreen(),
          '/notes':    (_) => const DoctorNotesScreen(),
        },
      ),
    );
  }
}
