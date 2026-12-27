import type { BadgeGroup } from "@/types/domain";

export interface BadgeGroupMeta {
  key: BadgeGroup;
  code: string;
  title: string;
  subtitle: string;
}

export const CORE_BADGE_GROUPS: readonly BadgeGroupMeta[] = [
  {
    key: "technical",
    code: "A",
    title: "Technical Badges",
    subtitle: "Awarded only after practical evaluation and human T&P competency verification.",
  },
  {
    key: "achievement",
    code: "B",
    title: "Achievement Badges",
    subtitle: "Recognizes verified multi-category breadth, clean integrity scores, and engineering collaboration.",
  },
  {
    key: "milestone",
    code: "C",
    title: "Milestone Badges",
    subtitle: "Major readiness milestones across verified skills, GitHub provenance, portfolio, and placement gates.",
  },
] as const;

export const RARITY_TONES = {
  common: "neutral",
  rare: "lavender",
  epic: "info",
  legendary: "yellow",
} as const;
