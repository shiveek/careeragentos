from enum import Enum
from typing import Set


class ApplicationStatus(str, Enum):
    DISCOVERED = "DISCOVERED"
    MATCHED = "MATCHED"
    READY = "READY"
    PREPARED = "PREPARED"
    READY_FOR_USER_APPROVAL = "READY_FOR_USER_APPROVAL"
    USER_APPROVED = "USER_APPROVED"
    NEEDS_ACTION = "NEEDS_ACTION"
    SUBMITTED = "SUBMITTED"
    ASSESSMENT = "ASSESSMENT"
    INTERVIEW = "INTERVIEW"
    OFFER = "OFFER"
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"
    CLOSED = "CLOSED"


ACTIVE_STATUSES: Set[str] = {
    ApplicationStatus.DISCOVERED.value,
    ApplicationStatus.MATCHED.value,
    ApplicationStatus.READY.value,
    ApplicationStatus.PREPARED.value,
    ApplicationStatus.READY_FOR_USER_APPROVAL.value,
    ApplicationStatus.USER_APPROVED.value,
    ApplicationStatus.NEEDS_ACTION.value,
    ApplicationStatus.SUBMITTED.value,
    ApplicationStatus.ASSESSMENT.value,
    ApplicationStatus.INTERVIEW.value,
}

TERMINAL_STATUSES: Set[str] = {
    ApplicationStatus.REJECTED.value,
    ApplicationStatus.WITHDRAWN.value,
    ApplicationStatus.CLOSED.value,
}

ALLOWED_TRANSITIONS: dict[str, Set[str]] = {
    ApplicationStatus.DISCOVERED.value: {
        ApplicationStatus.MATCHED.value,
        ApplicationStatus.READY.value,
        ApplicationStatus.WITHDRAWN.value,
        ApplicationStatus.CLOSED.value,
    },
    ApplicationStatus.MATCHED.value: {
        ApplicationStatus.READY.value,
        ApplicationStatus.WITHDRAWN.value,
        ApplicationStatus.CLOSED.value,
    },
    ApplicationStatus.READY.value: {
        ApplicationStatus.PREPARED.value,
        ApplicationStatus.READY_FOR_USER_APPROVAL.value,
        ApplicationStatus.NEEDS_ACTION.value,
        ApplicationStatus.WITHDRAWN.value,
        ApplicationStatus.CLOSED.value,
    },
    ApplicationStatus.PREPARED.value: {
        ApplicationStatus.READY_FOR_USER_APPROVAL.value,
        ApplicationStatus.USER_APPROVED.value,
        ApplicationStatus.NEEDS_ACTION.value,
        ApplicationStatus.SUBMITTED.value,
        ApplicationStatus.WITHDRAWN.value,
        ApplicationStatus.CLOSED.value,
    },
    ApplicationStatus.READY_FOR_USER_APPROVAL.value: {
        ApplicationStatus.USER_APPROVED.value,
        ApplicationStatus.PREPARED.value,
        ApplicationStatus.WITHDRAWN.value,
        ApplicationStatus.CLOSED.value,
    },
    ApplicationStatus.USER_APPROVED.value: {
        ApplicationStatus.PREPARED.value,
        ApplicationStatus.NEEDS_ACTION.value,
        ApplicationStatus.SUBMITTED.value,
        ApplicationStatus.READY_FOR_USER_APPROVAL.value,
        ApplicationStatus.WITHDRAWN.value,
        ApplicationStatus.CLOSED.value,
    },
    ApplicationStatus.NEEDS_ACTION.value: {
        ApplicationStatus.PREPARED.value,
        ApplicationStatus.USER_APPROVED.value,
        ApplicationStatus.SUBMITTED.value,
        ApplicationStatus.WITHDRAWN.value,
        ApplicationStatus.CLOSED.value,
    },
    ApplicationStatus.SUBMITTED.value: {
        ApplicationStatus.ASSESSMENT.value,
        ApplicationStatus.INTERVIEW.value,
        ApplicationStatus.OFFER.value,
        ApplicationStatus.REJECTED.value,
        ApplicationStatus.WITHDRAWN.value,
        ApplicationStatus.CLOSED.value,
    },
    ApplicationStatus.ASSESSMENT.value: {
        ApplicationStatus.INTERVIEW.value,
        ApplicationStatus.OFFER.value,
        ApplicationStatus.REJECTED.value,
        ApplicationStatus.WITHDRAWN.value,
        ApplicationStatus.CLOSED.value,
    },
    ApplicationStatus.INTERVIEW.value: {
        ApplicationStatus.OFFER.value,
        ApplicationStatus.REJECTED.value,
        ApplicationStatus.WITHDRAWN.value,
        ApplicationStatus.CLOSED.value,
    },
    ApplicationStatus.OFFER.value: {
        ApplicationStatus.WITHDRAWN.value,
        ApplicationStatus.CLOSED.value,
    },
    ApplicationStatus.REJECTED.value: {
        ApplicationStatus.CLOSED.value,
    },
    ApplicationStatus.WITHDRAWN.value: {
        ApplicationStatus.CLOSED.value,
    },
    ApplicationStatus.CLOSED.value: set(),
}


class ApplicationStateError(ValueError):
    """Raised when an invalid application state transition is attempted."""
    pass


def validate_status_transition(current_status: str, new_status: str) -> None:
    """
    Validates if transitioning from current_status to new_status is allowed.
    Raises ApplicationStateError if the transition is invalid.
    """
    if current_status == new_status:
        return

    allowed = ALLOWED_TRANSITIONS.get(current_status, set())
    if new_status not in allowed:
        raise ApplicationStateError(
            f"Invalid state transition from '{current_status}' to '{new_status}'."
        )
