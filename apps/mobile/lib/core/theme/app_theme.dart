import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

class AppTheme {
  const AppTheme._();

  // Core TalentTrace Brand Tokens
  static const Color warmWhite = Color(0xFFF7F7F5);
  static const Color pureWhite = Color(0xFFFFFFFF);
  static const Color softIvory = Color(0xFFEFEEE9);
  static const Color inkBlack = Color(0xFF151313);
  static const Color coralOrange = Color(0xFFFF5734);
  static const Color coralSoft = Color(0xFFFFE8E2);
  static const Color lavender = Color(0xFFBE94F5);
  static const Color lavenderSoft = Color(0xFFF2EAFE);
  static const Color lavenderDeep = Color(0xFF5A3494);
  static const Color sunshineYellow = Color(0xFFFCCC42);
  static const Color yellowSoft = Color(0xFFFEF5D4);

  // Neutral Text & Borders
  static const Color textPrimary = inkBlack;
  static const Color textSecondary = Color(0xFF4A4746);
  static const Color textMuted = Color(0xFF6E6A68);
  static const Color border = Color(0xFFD8D4CA);

  // Semantic Colors
  static const Color successText = Color(0xFF146C43);
  static const Color successBg = Color(0xFFDCF7E8);
  static const Color warningText = Color(0xFF7C4D00);
  static const Color warningBg = Color(0xFFFEF3C7);
  static const Color dangerText = Color(0xFFA61D14);
  static const Color dangerBg = Color(0xFFFEE4E2);

  static ThemeData light({bool allowRuntimeFontFetch = false}) {
    GoogleFonts.config.allowRuntimeFetching = allowRuntimeFontFetch;

    final kodchasanFamily = GoogleFonts.kodchasan().fontFamily;
    final textTheme = TextTheme(
      headlineMedium: TextStyle(
        fontFamily: kodchasanFamily,
        fontSize: 20,
        fontWeight: FontWeight.w700,
        color: textPrimary,
        height: 1.2,
      ),
      titleLarge: TextStyle(
        fontFamily: kodchasanFamily,
        fontSize: 16.5,
        fontWeight: FontWeight.w700,
        color: textPrimary,
      ),
      titleMedium: TextStyle(
        fontFamily: kodchasanFamily,
        fontSize: 14.5,
        fontWeight: FontWeight.w700,
        color: textPrimary,
      ),
      bodyLarge: TextStyle(
        fontFamily: kodchasanFamily,
        fontSize: 13.5,
        fontWeight: FontWeight.w400,
        color: textPrimary,
        height: 1.45,
      ),
      bodyMedium: TextStyle(
        fontFamily: kodchasanFamily,
        fontSize: 12.5,
        fontWeight: FontWeight.w400,
        color: textSecondary,
        height: 1.4,
      ),
      labelLarge: TextStyle(
        fontFamily: kodchasanFamily,
        fontSize: 13,
        fontWeight: FontWeight.w600,
      ),
    );

    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.light,
      fontFamily: kodchasanFamily,
      scaffoldBackgroundColor: warmWhite,
      textTheme: textTheme,
      colorScheme: const ColorScheme.light(
        primary: coralOrange,
        secondary: lavender,
        tertiary: sunshineYellow,
        surface: pureWhite,
        error: dangerText,
        onPrimary: pureWhite,
        onSecondary: inkBlack,
        onSurface: inkBlack,
        outline: border,
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: warmWhite,
        foregroundColor: inkBlack,
        elevation: 0,
        scrolledUnderElevation: 1,
        surfaceTintColor: Colors.transparent,
        titleTextStyle: TextStyle(
          fontFamily: kodchasanFamily,
          fontSize: 15.5,
          fontWeight: FontWeight.w700,
          color: inkBlack,
        ),
      ),
      cardTheme: CardThemeData(
        color: pureWhite,
        elevation: 2,
        shadowColor: inkBlack.withValues(alpha: 0.14),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(18),
          side: const BorderSide(color: border, width: 1.5),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: pureWhite,
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: border, width: 1.5),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: border, width: 1.5),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: inkBlack, width: 2),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: coralOrange,
          foregroundColor: pureWhite,
          minimumSize: const Size(0, 44),
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 11),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
            side: const BorderSide(color: inkBlack, width: 1.5),
          ),
          elevation: 2,
          shadowColor: inkBlack,
          textStyle: TextStyle(
            fontFamily: kodchasanFamily,
            fontSize: 13,
            fontWeight: FontWeight.w700,
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: inkBlack,
          backgroundColor: pureWhite,
          minimumSize: const Size(0, 42),
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
          side: const BorderSide(color: inkBlack, width: 1.5),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
          textStyle: TextStyle(
            fontFamily: kodchasanFamily,
            fontSize: 13,
            fontWeight: FontWeight.w700,
          ),
        ),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: pureWhite,
        indicatorColor: lavenderSoft,
        elevation: 6,
        shadowColor: inkBlack.withValues(alpha: 0.16),
        height: 62,
        labelTextStyle: WidgetStateProperty.resolveWith(
          (states) => TextStyle(
            fontFamily: kodchasanFamily,
            fontSize: 10.5,
            fontWeight: states.contains(WidgetState.selected)
                ? FontWeight.w700
                : FontWeight.w500,
            color: states.contains(WidgetState.selected) ? inkBlack : textMuted,
          ),
        ),
      ),
    );
  }
}
