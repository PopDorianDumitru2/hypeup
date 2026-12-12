from typing import List, Literal, Optional, Tuple
from pydantic import BaseModel

AccountRole = Literal["BRAND", "EVENT", "INFLUENCER"]
AuditStatus = Literal["PENDING", "AUDITING", "VERIFIED", "REJECTED"]
PipelineMode = Literal["TRANSCRIPT_TARGETED", "MUSIC_ONLY_FALLBACK"]
OfferStatus = Literal["PENDING", "ACCEPTED", "DECLINED"]


class CampaignRules(BaseModel):
    minViews: int = 5000
    minEngagementRatio: float = 0.015
    requiredSpokenPhrase: Optional[str] = None
    targetBrandName: str
    minBrandMentions: int = 1
    requireLogoVisibility: bool = True
    minLogoAreaPct: float = 2.0
    requirePositiveSentiment: bool = True
    requireCampaignDisclosure: bool = True
    bannedCompetitors: List[str] = []
    blockHateSpeech: bool = True
    minDurationSec: int = 7
    maxDurationSec: int = 60
    requiredHashtags: List[str] = []
    targetAudioTrack: Optional[str] = None


class LogoDetection(BaseModel):
    label: str
    isCompetitor: bool
    confidence: float
    box2d: Tuple[int, int, int, int]  # [ymin, xmin, ymax, xmax] in 0..1000
    screenAreaPct: float


class AuditedFrame(BaseModel):
    timestampSec: float
    imageUrl: str
    detections: List[LogoDetection]


class RuleCheckResult(BaseModel):
    ruleKey: str
    label: str
    passed: bool
    evidence: str


class VideoMetrics(BaseModel):
    views: int
    likes: int
    comments: int
    durationSec: float
    engagementRatio: float
    fraudSuspected: bool


class AuditScorecard(BaseModel):
    submissionId: str
    campaignId: str
    influencerHandle: str
    videoUrl: str
    status: AuditStatus
    pipelineMode: PipelineMode
    metrics: VideoMetrics
    transcript: str
    sentiment: Literal["POSITIVE", "NEUTRAL", "NEGATIVE"]
    ruleChecks: List[RuleCheckResult]
    auditedFrames: List[AuditedFrame]
    avgLogoAreaPct: float
    emvEur: float
    payoutReleasedEur: float
    auditCostUsd: float
    latencyMs: int


class EventClip(BaseModel):
    id: str
    campaignId: str
    title: str
    reasonTag: Literal["CROWD_PEAK", "SPONSOR_VISIBLE", "CHORUS_DROP", "FIREWORKS"]
    startSec: float
    endSec: float
    clipUrl: str
