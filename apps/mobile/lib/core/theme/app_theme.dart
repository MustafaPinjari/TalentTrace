import 'package:flutter/material.dart';

class AppTheme {
  const AppTheme._();

  static const Color canvas = Color(0xFF0D1117);
  static const Color surface = Color(0xFF131B29);
  static const Color border = Color(0xFF283548);
  static const Color accentOrange = Color(0xFFF97316);
  static const Color accentViolet = Color(0xFF8B5CF6);
  static const Color textPrimary = Color(0xFFF8FAFC);
  static const Color textSecondary = Color(0xFF94A3B8);

  static ThemeData dark() {
    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      scaffoldBackgroundColor: canvas,
      colorScheme: const ColorScheme.dark(
        primary: accentOrange,
        secondary: accentViolet,
        surface: surface,
        onPrimary: Color(0xFF0D1117),
        onSecondary: textPrimary,
        onSurface: textPrimary,
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: canvas,
        foregroundColor: textPrimary,
        elevation: 0,
      ),
      cardTheme: CardThemeData(
        color: surface,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(12),
          side: const BorderSide(color: border),
        ),
      ),
    );
  }
}
