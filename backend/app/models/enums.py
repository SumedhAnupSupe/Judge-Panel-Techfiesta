from enum import StrEnum


class EvaluationRound(StrEnum):
    ONLINE = "online"
    OFFLINE = "offline"


class RubricStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    FROZEN = "frozen"


class EvaluationStatus(StrEnum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    REOPENED = "reopened"


class AuditActorType(StrEnum):
    ADMIN = "admin"
    JUDGE = "judge"
    SYSTEM = "system"


class AuditAction(StrEnum):
    DRAFT_SAVED = "draft_saved"
    SUBMITTED = "submitted"
    REOPENED = "reopened"
    RESUBMITTED = "resubmitted"
    MARKS_UPDATED = "marks_updated"
