from pydantic import BaseModel
from typing import List, Optional


class Inject(BaseModel):
    id: int
    time: str             # e.g. "T+30min"
    title: str
    description: str
    expected_phase: str   # detection / containment / eradication / recovery / communication


class Scenario(BaseModel):
    incident_type: str
    sector: str
    org_size: str
    difficulty: str
    context: str
    assets: List[str]
    iocs: List[str]       # fictional indicators only
    injects: List[Inject]


class TimelineEntry(BaseModel):
    inject_id: int
    shown_at: str
    decision: Optional[str] = None
    decided_at: Optional[str] = None
    consequence: Optional[str] = None
    severity: Optional[str] = None   # worsening / stable / contained


class SimState(BaseModel):
    scenario: Scenario
    timeline: List[TimelineEntry] = []
    metrics: dict = {}
    postmortem: Optional[str] = None