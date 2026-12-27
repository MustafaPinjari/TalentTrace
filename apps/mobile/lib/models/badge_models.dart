class MobileBadgeDefinition {
  const MobileBadgeDefinition({
    required this.id,
    required this.slug,
    required this.name,
    required this.description,
    required this.category,
    required this.badgeGroup,
    required this.mobileAsset,
    required this.unlockCriteria,
    required this.rarity,
    required this.verificationRequirement,
    required this.isCore22,
  });

  final String id;
  final String slug;
  final String name;
  final String description;
  final String category;
  final String badgeGroup;
  final String mobileAsset;
  final String unlockCriteria;
  final String rarity;
  final String verificationRequirement;
  final bool isCore22;

  factory MobileBadgeDefinition.fromJson(Map<String, dynamic> json) {
    return MobileBadgeDefinition(
      id: (json['id'] ?? '').toString(),
      slug: (json['slug'] ?? '').toString(),
      name: (json['name'] ?? '').toString(),
      description: (json['description'] ?? '').toString(),
      category: (json['category'] ?? '').toString(),
      badgeGroup: (json['badge_group'] ?? 'technical').toString(),
      mobileAsset: (json['mobile_asset'] ?? '').toString(),
      unlockCriteria: (json['unlock_criteria'] ?? '').toString(),
      rarity: (json['rarity'] ?? 'common').toString(),
      verificationRequirement: (json['verification_requirement'] ?? '').toString(),
      isCore22: json['is_core_22'] == true,
    );
  }
}

class MobileBadgeAward {
  const MobileBadgeAward({
    required this.id,
    required this.badgeSlug,
    required this.badgeName,
    required this.description,
    required this.category,
    required this.badgeGroup,
    required this.mobileAsset,
    required this.rarity,
    required this.unlockCriteria,
    required this.verificationRequirement,
    required this.isCore22,
    required this.status,
    required this.verificationCode,
    required this.awardReason,
    required this.earnedAt,
  });

  final String id;
  final String badgeSlug;
  final String badgeName;
  final String description;
  final String category;
  final String badgeGroup;
  final String mobileAsset;
  final String rarity;
  final String unlockCriteria;
  final String verificationRequirement;
  final bool isCore22;
  final String status;
  final String verificationCode;
  final String awardReason;
  final String earnedAt;

  factory MobileBadgeAward.fromJson(Map<String, dynamic> json) {
    return MobileBadgeAward(
      id: (json['id'] ?? '').toString(),
      badgeSlug: (json['badge_slug'] ?? '').toString(),
      badgeName: (json['badge_name'] ?? '').toString(),
      description: (json['description'] ?? '').toString(),
      category: (json['category'] ?? '').toString(),
      badgeGroup: (json['badge_group'] ?? 'technical').toString(),
      mobileAsset: (json['mobile_asset'] ?? '').toString(),
      rarity: (json['rarity'] ?? 'common').toString(),
      unlockCriteria: (json['unlock_criteria'] ?? '').toString(),
      verificationRequirement: (json['verification_requirement'] ?? '').toString(),
      isCore22: json['is_core_22'] == true,
      status: (json['status'] ?? 'earned').toString(),
      verificationCode: (json['verification_code'] ?? '').toString(),
      awardReason: (json['award_reason'] ?? '').toString(),
      earnedAt: (json['earned_at'] ?? '').toString(),
    );
  }
}

class MobileLockedBadgeProgress {
  const MobileLockedBadgeProgress({
    required this.definition,
    required this.progressPercent,
    required this.progressDetail,
  });

  final MobileBadgeDefinition definition;
  final int progressPercent;
  final String progressDetail;

  factory MobileLockedBadgeProgress.fromJson(Map<String, dynamic> json) {
    return MobileLockedBadgeProgress(
      definition: MobileBadgeDefinition.fromJson(
        (json['definition'] as Map<String, dynamic>?) ?? const {},
      ),
      progressPercent: int.tryParse((json['progress_percent'] ?? '0').toString()) ?? 0,
      progressDetail: (json['progress_detail'] ?? '').toString(),
    );
  }
}

class MobileBadgeCollection {
  const MobileBadgeCollection({
    required this.earned,
    required this.locked,
    required this.recentEarned,
  });

  final List<MobileBadgeAward> earned;
  final List<MobileLockedBadgeProgress> locked;
  final List<MobileBadgeAward> recentEarned;

  factory MobileBadgeCollection.fromJson(Map<String, dynamic> json) {
    final earnedList = ((json['earned'] as List<dynamic>?) ?? const [])
        .whereType<Map<String, dynamic>>()
        .map(MobileBadgeAward.fromJson)
        .toList();
    final lockedList = ((json['locked'] as List<dynamic>?) ?? const [])
        .whereType<Map<String, dynamic>>()
        .map(MobileLockedBadgeProgress.fromJson)
        .toList();
    final recentList = ((json['recent_earned'] as List<dynamic>?) ?? const [])
        .whereType<Map<String, dynamic>>()
        .map(MobileBadgeAward.fromJson)
        .toList();
    return MobileBadgeCollection(
      earned: earnedList,
      locked: lockedList,
      recentEarned: recentList,
    );
  }
}
