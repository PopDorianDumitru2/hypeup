export type AccountRole = 'BRAND' | 'EVENT' | 'INFLUENCER';
export type AuditStatus = 'PENDING' | 'AUDITING' | 'VERIFIED' | 'REJECTED';
export type PipelineMode = 'TRANSCRIPT_TARGETED' | 'MUSIC_ONLY_FALLBACK';
export type OfferStatus = 'PENDING' | 'ACCEPTED' | 'DECLINED';

export interface CampaignRules {
  minViews: number;
  minEngagementRatio: number; // (likes + comments) / views anti-fraud floor
  requiredSpokenPhrase?: string;
  targetBrandName: string;
  minBrandMentions: number;
  requireLogoVisibility: boolean;
  minLogoAreaPct: number;
  requirePositiveSentiment: boolean;
  requireCampaignDisclosure: boolean;
  bannedCompetitors: string[];
  blockHateSpeech: boolean;
  minDurationSec: number;
  maxDurationSec: number;
  requiredHashtags: string[];
  targetAudioTrack?: string;
}

export interface Campaign {
  id: string;
  orgName: string;
  role: 'BRAND' | 'EVENT';
  logoUrl: string;
  title: string;
  description: string;
  websiteUrl: string;
  targetAudience: string;
  tags: string[];
  budgetEur: number;
  escrowRemainingEur: number;
  maxVideos: number;
  payoutPerVideoEur: number;
  rules: CampaignRules;
}

export interface BlindOffer {
  id: string;
  campaignId: string;
  influencerHandle: string;
  influencerZone: string;
  offeredPayoutEur: number;
  message: string;
  status: OfferStatus;
  createdAt: string;
}

export interface LogoDetection {
  label: string;
  isCompetitor: boolean;
  confidence: number;
  box2d: [number, number, number, number]; // [ymin, xmin, ymax, xmax] normalized 0..1000
  screenAreaPct: number;
}

export interface AuditedFrame {
  timestampSec: number;
  imageUrl: string;
  detections: LogoDetection[];
}

export interface RuleCheckResult {
  ruleKey: string;
  label: string;
  passed: boolean;
  evidence: string;
}

export interface AuditScorecard {
  submissionId: string;
  campaignId: string;
  influencerHandle: string;
  videoUrl: string;
  status: AuditStatus;
  pipelineMode: PipelineMode;
  metrics: {
    views: number;
    likes: number;
    comments: number;
    durationSec: number;
    engagementRatio: number;
    fraudSuspected: boolean;
  };
  transcript: string;
  sentiment: 'POSITIVE' | 'NEUTRAL' | 'NEGATIVE';
  ruleChecks: RuleCheckResult[];
  auditedFrames: AuditedFrame[];
  avgLogoAreaPct: number;
  emvEur: number;
  payoutReleasedEur: number;
  auditCostUsd: number;
  latencyMs: number;
}

export interface EventClip {
  id: string;
  campaignId: string;
  title: string;
  reasonTag: 'CROWD_PEAK' | 'SPONSOR_VISIBLE' | 'CHORUS_DROP' | 'FIREWORKS';
  startSec: number;
  endSec: number;
  clipUrl: string;
}

export interface OrganicLead {
  id: string;
  handle: string;
  platform: 'TIKTOK' | 'INSTAGRAM';
  videoUrl: string;
  views: number;
  likes: number;
  comments: number;
  estimatedMissedEur: number;
  suggestedInviteText: string;
}
