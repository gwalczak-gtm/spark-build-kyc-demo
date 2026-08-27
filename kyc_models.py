from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime
import uuid

class EntityType(str, Enum):
    INDIVIDUAL = "INDIVIDUAL"
    CORPORATE = "CORPORATE"

class RiskRating(str, Enum):
    LOW_RISK = "LOW_RISK"
    MEDIUM_RISK = "MEDIUM_RISK"
    HIGH_RISK = "HIGH_RISK"
    CRITICAL_RISK = "CRITICAL_RISK"

class AnalystStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    ESCALATED = "ESCALATED"

class EntityInput(BaseModel):
    entity_type: EntityType = EntityType.INDIVIDUAL
    name: str = Field(..., description="Full Name of Person or Registered Legal Name of Company")
    country: Optional[str] = Field("PL", description="Country of citizenship / registration")
    registration_id_or_pesel: Optional[str] = Field(None, description="PESEL, KRS, NIP, LEI, or Passport ID")
    dob_or_founding_date: Optional[str] = Field(None, description="Date of Birth or Incorporation Date")
    role_or_industry: Optional[str] = Field(None, description="Occupation, PEP role, or business sector")
    raw_input: Optional[str] = Field(None, description="Original text entered by analyst")

class SearchQuery(BaseModel):
    query_text: str
    language: str = "PL"
    category: str = "GENERAL"  # PEP, SANCTIONS, ADVERSE_MEDIA, GENERAL

class EntityProfile(BaseModel):
    input_data: EntityInput
    search_queries: List[SearchQuery] = []
    key_attributes: List[str] = []

class OSINTItem(BaseModel):
    title: str
    url: str
    publisher: str
    snippet: str
    published_date: Optional[str] = None
    category: str = "NEWS"

class MatchAssessment(BaseModel):
    item: OSINTItem
    is_match: bool = False
    match_confidence: float = Field(0.0, ge=0.0, le=1.0, description="Confidence that this news/item is about the exact entity")
    match_reasoning: str = ""
    adverse_media_severity: int = Field(0, ge=0, le=100)
    pep_flag: bool = False
    sanction_flag: bool = False
    key_findings: List[str] = []

class RiskScoreBreakdown(BaseModel):
    pep_score: int = Field(0, ge=0, le=100)
    sanctions_score: int = Field(0, ge=0, le=100)
    adverse_media_score: int = Field(0, ge=0, le=100)
    jurisdiction_score: int = Field(0, ge=0, le=100)
    raw_score: float = 0.0
    match_confidence: float = 0.0
    final_score: int = Field(0, ge=0, le=100)
    rating: RiskRating = RiskRating.LOW_RISK

class AuditTrailReport(BaseModel):
    analysis_id: str = Field(default_factory=lambda: f"KYC-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    entity_input: EntityInput
    profile: EntityProfile
    assessed_matches: List[MatchAssessment] = []
    score_breakdown: RiskScoreBreakdown
    summary_executive: str = ""
    key_red_flags: List[str] = []
    recommendation: str = ""
    analyst_action: Dict[str, Any] = Field(default_factory=lambda: {"status": AnalystStatus.PENDING.value, "notes": "", "reviewed_by": None})
