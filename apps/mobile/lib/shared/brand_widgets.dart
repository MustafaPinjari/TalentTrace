import 'package:flutter/material.dart';

import '../core/theme/app_theme.dart';

class TalentTraceInkCard extends StatelessWidget {
  const TalentTraceInkCard({
    super.key,
    required this.child,
    this.backgroundColor = AppTheme.pureWhite,
    this.borderColor = AppTheme.inkBlack,
    this.padding = const EdgeInsets.all(18),
    this.shadowOffset = 4,
  });

  final Widget child;
  final Color backgroundColor;
  final Color borderColor;
  final EdgeInsetsGeometry padding;
  final double shadowOffset;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: backgroundColor,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: borderColor, width: 1.75),
        boxShadow: [
          BoxShadow(
            color: AppTheme.inkBlack.withValues(alpha: 0.9),
            offset: Offset(0, shadowOffset),
            blurRadius: 0,
          ),
        ],
      ),
      padding: padding,
      child: child,
    );
  }
}

class TalentTraceBrandBadge extends StatelessWidget {
  const TalentTraceBrandBadge({
    super.key,
    required this.label,
    this.backgroundColor = AppTheme.lavenderSoft,
    this.textColor = AppTheme.lavenderDeep,
    this.borderColor = AppTheme.lavender,
  });

  final String label;
  final Color backgroundColor;
  final Color textColor;
  final Color borderColor;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: backgroundColor,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: borderColor, width: 1.25),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 12,
          fontWeight: FontWeight.w700,
          color: textColor,
        ),
      ),
    );
  }
}

class TalentTraceMark extends StatelessWidget {
  const TalentTraceMark({super.key, this.size = 36});

  final double size;

  @override
  Widget build(BuildContext context) {
    return Image.asset(
      'assets/branding/talenttrace-logo.png',
      height: size,
      fit: BoxFit.contain,
      errorBuilder: (context, error, stackTrace) => Container(
        width: size,
        height: size,
        decoration: BoxDecoration(
          color: AppTheme.lavenderSoft,
          borderRadius: BorderRadius.circular(10),
          border: Border.all(color: AppTheme.inkBlack, width: 1.75),
        ),
        child: const Center(
          child: Text(
            'T',
            style: TextStyle(
              fontWeight: FontWeight.w800,
              color: AppTheme.coralOrange,
            ),
          ),
        ),
      ),
    );
  }
}

class TalentTraceFullLogo extends StatelessWidget {
  const TalentTraceFullLogo({super.key, this.height = 56});

  final double height;

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: BorderRadius.circular(12),
      child: Image.asset(
        'assets/branding/talenttrace-logo.png',
        height: height,
        fit: BoxFit.contain,
        errorBuilder: (context, error, stackTrace) => const Text(
          'TalentTrace',
          style: TextStyle(
            fontSize: 24,
            fontWeight: FontWeight.w700,
            color: AppTheme.inkBlack,
          ),
        ),
      ),
    );
  }
}
