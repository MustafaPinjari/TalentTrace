import 'package:flutter/material.dart';

import '../core/theme/app_theme.dart';

class TalentTraceInkCard extends StatelessWidget {
  const TalentTraceInkCard({
    super.key,
    required this.child,
    this.backgroundColor = AppTheme.pureWhite,
    this.borderColor = AppTheme.inkBlack,
    this.padding = const EdgeInsets.all(14),
    this.shadowOffset = 3,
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
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: borderColor, width: 1.5),
        boxShadow: [
          BoxShadow(
            color: AppTheme.inkBlack.withValues(alpha: 0.88),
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
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: backgroundColor,
        borderRadius: BorderRadius.circular(7),
        border: Border.all(color: borderColor, width: 1.15),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 10.5,
          fontWeight: FontWeight.w700,
          color: textColor,
        ),
      ),
    );
  }
}

class TalentTraceMark extends StatelessWidget {
  const TalentTraceMark({super.key, this.size = 30});

  final double size;

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: BorderRadius.circular(size * 0.24),
      child: Image.asset(
        'assets/branding/talenttrace-icon.png',
        width: size,
        height: size,
        fit: BoxFit.cover,
        errorBuilder: (context, error, stackTrace) => Container(
          width: size,
          height: size,
          decoration: BoxDecoration(
            color: AppTheme.lavenderSoft,
            borderRadius: BorderRadius.circular(size * 0.24),
            border: Border.all(color: AppTheme.inkBlack, width: 1.5),
          ),
          child: const Center(
            child: Text(
              'T',
              style: TextStyle(
                fontWeight: FontWeight.w800,
                fontSize: 14,
                color: AppTheme.coralOrange,
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class TalentTraceFullLogo extends StatelessWidget {
  const TalentTraceFullLogo({super.key, this.height = 46});

  final double height;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        TalentTraceMark(size: height),
        const SizedBox(width: 10),
        Flexible(
          child: ClipRRect(
            borderRadius: BorderRadius.circular(8),
            child: Image.asset(
              'assets/branding/talenttrace-logo.png',
              height: height * 0.82,
              fit: BoxFit.contain,
              errorBuilder: (context, error, stackTrace) => const Text(
                'TalentTrace',
                style: TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.inkBlack,
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }
}
