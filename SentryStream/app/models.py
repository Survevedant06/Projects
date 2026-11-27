from datetime import datetime, timezone
from typing import List, Optional
from sqlmodel import Field, Relationship, SQLModel, JSON, Column

class Target(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    url: str = Field(index=True, unique=True)
    label: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(tz=timezone.utc))
    last_scanned_at: Optional[datetime] = None
    last_status: Optional[str] = Field(default="scanning")
    trust_score: Optional[int] = Field(default=None)
    risk_level: Optional[str] = Field(default=None)

    # Relationship to scan results (cascade delete so removing a target cleans up its history)
    results: List["ScanResult"] = Relationship(
        back_populates="target_rel",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )

class ScanResult(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    target_id: int = Field(foreign_key="target.id")
    target_url: Optional[str] = Field(default=None)
    scan_id: str = Field(index=True)
    aggregate_status: str
    trust_score: int = Field(default=100)
    risk_level: str = Field(default="Low")
    duration_ms: int
    started_at: datetime
    finished_at: datetime
    
    # Store the list of check results and insights as JSON
    checks: List[dict] = Field(default_factory=list, sa_column=Column(JSON))
    insights: List[str] = Field(default_factory=list, sa_column=Column(JSON))

    target_rel: Target = Relationship(back_populates="results")
