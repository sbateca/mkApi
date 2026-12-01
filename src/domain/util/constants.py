from datetime import timedelta
from enum import Enum, StrEnum

DOMAIN_ERROR_MESSAGE = "A domain error occurred"
UNEXPECTED_ERROR_MESSAGE = "An unexpected error occurred"

CLIENT_ALREADY_EXISTS_ERROR_MESSAGE = "The client already exists."
CLIENT_NOT_FOUND_ERROR_MESSAGE = "The client was not found."

ANALYSIS_METHOD_ALREADY_EXISTS_ERROR_MESSAGE = "The analysis method already exists."
ANALYSIS_METHOD_NOT_FOUND_ERROR_MESSAGE = "The analysis method was not found."

TEST_TYPE_ALREADY_EXISTS_ERROR_MESSAGE = "The test type already exists."
TEST_TYPE_NOT_FOUND_ERROR_MESSAGE = "The test type was not found."
TEST_TYPE_CONSISTENCY_ERROR_MESSAGE = (
    "Test type inconsistency between test and analyte."
)

ANALYTE_ALREADY_EXISTS_ERROR_MESSAGE = (
    "An analyte with this name already exists for this test type."
)
ANALYTE_NOT_FOUND_ERROR_MESSAGE = "The analyte was not found."

SAMPLE_TYPE_ALREADY_EXISTS_ERROR_MESSAGE = "The sample type already exists."
SAMPLE_TYPE_NOT_FOUND_ERROR_MESSAGE = "The sample type was not found."

CRITERIA_ALREADY_EXISTS_ERROR_MESSAGE = "The criteria already exists."
CRITERIA_NOT_FOUND_ERROR_MESSAGE = "The criteria was not found."

SAMPLE_ALREADY_EXISTS_ERROR_MESSAGE = "The sample already exists."
SAMPLE_NOT_FOUND_ERROR_MESSAGE = "The sample was not found."
SAMPLE_IN_USE_ERROR_MESSAGE = (
    "The sample cannot be deleted while linked to tests or reports."
)
SAMPLE_CLIENT_CHANGE_WITH_APPROVED_REPORT_ERROR_MESSAGE = (
    "The client cannot be changed when the sample has an approved report."
)

TEST_NOT_FOUND_ERROR_MESSAGE = "The test was not found."
LINKED_REPORT_TEST_ERROR_MESSAGE = (
    "A test linked to a report can only be changed through that report."
)
TEST_IDS_MUST_BE_UNIQUE_ERROR_MESSAGE = "Test IDs must be unique."

ROLE_NOT_FOUND_ERROR_MESSAGE = "The role was not found."
ROLE_ALREADY_EXISTS_ERROR_MESSAGE = "The role already exists."
USER_NOT_FOUND_ERROR_MESSAGE = "The user was not found."
USER_ALREADY_EXISTS_ERROR_MESSAGE = "The user already exists."
USER_CLIENT_REQUIRED_ERROR_MESSAGE = "A user with the Client role requires a client."
AUTHENTICATION_FAILED_ERROR_MESSAGE = (
    "Authentication failed. Invalid username or password."
)


CHALLENGE_VERIFICATION_FAILED_ERROR_MESSAGE = "Security verification failed."
CHALLENGE_VERIFICATION_UNAVAILABLE_ERROR_MESSAGE = (
    "Security verification is unavailable."
)


ACTION_UNSUPPORTED_ERROR_MESSAGE = "This action is not available for this resource."
ACTION_FORBIDDEN_ERROR_MESSAGE = "Doesn't have permission to perform this action"
REPORT_ALREADY_EXISTS_ERROR_MESSAGE = "This sample already has a report."
REPORT_NOT_FOUND_ERROR_MESSAGE = "The report was not found."
REPORT_TEST_ID_ALREADY_EXISTS_ERROR_MESSAGE = "A new report test ID already exists."
REPORT_SAMPLE_CONSISTENCY_ERROR_MESSAGE = (
    "Every report test must belong to the report sample."
)
REPORT_ACTION_DENIED_ERROR_MESSAGE = "The report action was denied: {code} - {reason}"
REPORT_LIST_FORBIDDEN_ERROR_MESSAGE = "Cannot list reports"
REPORT_INVALID_STATUS_ERROR_MESSAGE = "Expected Approved"
REPORT_NOT_APPROVED_ERROR_MESSAGE = "Only approved reports can be downloaded"
REPORT_NOT_DRAFT_ERROR_MESSAGE = "Only draft reports can be edited, deleted or approved"

CLIENT_HAS_VISITS_MESSAGE = "The client is associated with collection visits."
USER_HAS_VISITS_MESSAGE = "The user is assigned to collection visits."
VISIT_SAMPLE_CLIENT_MISMATCH_MESSAGE = (
    "The sample and visit must belong to the same client."
)
VISIT_SAMPLE_EXPIRED_MESSAGE = "Samples cannot be registered after the visit ends."
VISIT_SAMPLE_CANCELLED_MESSAGE = "Samples cannot be registered for a cancelled visit."
VISIT_CLIENT_CHANGE_MESSAGE = "The client cannot be changed once a visit has samples."
VISIT_NOT_FOUND_MESSAGE = "The visit was not found."
VISIT_CANCELLED_MESSAGE = "A cancelled visit cannot be rescheduled."
VISIT_COLLECTOR_NOT_FOUND_MESSAGE = "The collector must be a staff user."
VISIT_INVALID_INTERVAL_MESSAGE = (
    "Visit dates must include a time zone and the end must be after the start."
)

CALENDAR_SYNC_RETRY_DELAY = timedelta(minutes=1)


class ActionDecisionCode(Enum):
    FORBIDDEN = "forbidden"
    UNSUPPORTED_ACTION = "unsupported_action"
    LINKED_REPORT_TEST = "linked_report_test"
    INVALID_REPORT_STATUS = "invalid_report_status"
    REPORT_NOT_APPROVED = "report_not_approved"
    REPORT_NOT_DRAFT = "report_not_draft"


class UserRole(Enum):
    ADMIN = "Admin"
    TECHNICAL_DIRECTOR = "Technical Director"
    ANALYST = "Analyst"
    RECEPTIONIST = "Receptionist"
    CLIENT = "Client"


class ReportStatus(Enum):
    DRAFT = "draft"
    APPROVED = "approved"
    ISSUED = "issued"

    @classmethod
    def normalize(cls, status: "ReportStatus | str") -> str:
        return status.value if isinstance(status, cls) else status.strip().lower()


class ResourceType(Enum):
    VISIT = "visit"
    CLIENT = "client"
    ANALYSIS_METHOD = "analysis_method"
    TEST_TYPE = "test_type"
    ANALYTE = "analyte"
    SAMPLE_TYPE = "sample_type"
    CRITERIA = "criteria"
    SAMPLE = "sample"
    TEST = "test"
    ROLE = "role"
    USER = "user"
    REPORT = "report"


class CalendarSyncStatus(StrEnum):
    PENDING = "pending"
    SYNCED = "synced"
