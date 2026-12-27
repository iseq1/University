import 'package:material_ui/material_ui.dart';

import '../constants/app_colors.dart';

abstract final class AppTheme {
  static ThemeData get dark => _build(true);
  static ThemeData get light => _build(false);

  static ThemeData _build(bool dark) {
    final primary = dark ? AppColors.darkPrimary : AppColors.lightPrimary;
    final surface = dark ? AppColors.darkSurface : AppColors.lightSurface;
    final background = dark
        ? AppColors.darkBackground
        : AppColors.lightBackground;
    final foreground = dark ? AppColors.darkText : AppColors.lightText;
    final muted = dark ? AppColors.darkMuted : AppColors.lightMuted;
    final scheme =
        ColorScheme.fromSeed(
          seedColor: primary,
          brightness: dark ? Brightness.dark : Brightness.light,
        ).copyWith(
          primary: primary,
          surface: surface,
          onSurface: foreground,
          onSurfaceVariant: muted,
          onPrimary: dark ? const Color(0xFF171225) : Colors.white,
          secondaryContainer: dark
              ? const Color(0xFF383052)
              : const Color(0xFFDDD8F5),
        );
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: background,
      appBarTheme: AppBarTheme(
        backgroundColor: background,
        foregroundColor: foreground,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
        titleTextStyle: TextStyle(
          color: foreground,
          fontSize: 26,
          fontWeight: FontWeight.w700,
        ),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: surface,
        indicatorColor: scheme.secondaryContainer,
        height: 72,
        labelTextStyle: WidgetStatePropertyAll(
          TextStyle(fontSize: 10, color: muted),
        ),
      ),
      cardTheme: CardThemeData(
        color: surface,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size(0, 48),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
          ),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: surface,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: BorderSide.none,
        ),
      ),
    );
  }
}
