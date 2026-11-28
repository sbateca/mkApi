from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ReportVerification:
    report_number: str
    version: int
    issued_at: datetime
    sha256: str
    is_current: bool
