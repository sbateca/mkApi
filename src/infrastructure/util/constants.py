from enum import Enum

REPORT_PDF_UNAVAILABLE_MESSAGE = "Report PDF storage is unavailable."

TURNSTILE_SITEVERIFY_TIMEOUT_SECONDS = 5
TURNSTILE_LOGIN_ACTION = "login"
TURNSTILE_REPORT_VERIFICATION_ACTION = "verify_report"
TURNSTILE_WIDGET_SCRIPT_URL = "https://challenges.cloudflare.com/turnstile/v0/api.js"
TURNSTILE_INVALID_RESPONSE_MESSAGE = "Invalid Siteverify response"


class ClientErrorType(Enum):
    CLIENT_ALREADY_EXISTS = "CLIENT_ALREADY_EXISTS"
    CLIENT_NOT_FOUND = "CLIENT_NOT_FOUND"


class AnalysisMethodErrorType(Enum):
    ANALYSIS_METHOD_ALREADY_EXISTS = "ANALYSIS_METHOD_ALREADY_EXISTS"
    ANALYSIS_METHOD_NOT_FOUND = "ANALYSIS_METHOD_NOT_FOUND"


class TestTypeErrorType(Enum):
    TEST_TYPE_ALREADY_EXISTS = "TEST_TYPE_ALREADY_EXISTS"
    TEST_TYPE_NOT_FOUND = "TEST_TYPE_NOT_FOUND"


class AnalyteErrorType(Enum):
    ANALYTE_ALREADY_EXISTS = "ANALYTE_ALREADY_EXISTS"
    ANALYTE_NOT_FOUND = "ANALYTE_NOT_FOUND"


class SampleTypeErrorType(Enum):
    SAMPLE_TYPE_ALREADY_EXISTS = "SAMPLE_TYPE_ALREADY_EXISTS"
    SAMPLE_TYPE_NOT_FOUND = "SAMPLE_TYPE_NOT_FOUND"


class CriteriaErrorType(Enum):
    CRITERIA_ALREADY_EXISTS = "CRITERIA_ALREADY_EXISTS"
    CRITERIA_NOT_FOUND = "CRITERIA_NOT_FOUND"


class SampleErrorType(Enum):
    SAMPLE_IN_USE = "SAMPLE_IN_USE"
    SAMPLE_ALREADY_EXISTS = "SAMPLE_ALREADY_EXISTS"
    SAMPLE_NOT_FOUND = "SAMPLE_NOT_FOUND"


class TestErrorType(Enum):
    TEST_NOT_FOUND = "TEST_NOT_FOUND"


class UserErrorType(Enum):
    USER_ALREADY_EXISTS = "USER_ALREADY_EXISTS"
    USER_NOT_FOUND = "USER_NOT_FOUND"


class RoleErrorType(Enum):
    ROLE_ALREADY_EXISTS = "ROLE_ALREADY_EXISTS"
    ROLE_NOT_FOUND = "ROLE_NOT_FOUND"


class ReportErrorType(Enum):
    REPORT_ALREADY_EXISTS = "REPORT_ALREADY_EXISTS"
    REPORT_NOT_FOUND = "REPORT_NOT_FOUND"
    REPORT_ACTION_DENIED = "REPORT_ACTION_DENIED"


class DomainErrorType(Enum):
    DOMAIN_ERROR = "DOMAIN_ERROR"


class ValidationErrorType(Enum):
    VALIDATION_ERROR = "VALIDATION_ERROR"


class UnexpectedErrorType(Enum):
    UNEXPECTED_ERROR = "UNEXPECTED_ERROR"


class JsonResponseContentField(Enum):
    TYPE = "type"
    FIELD = "field"
    CODE = "code"
    MESSAGE = "message"
    ERRORS = "errors"


class JsonResponseHeaderField(Enum):
    WWW_AUTHENTICATE = "WWW-Authenticate"


class AuthenticationErrorType(Enum):
    AUTHENTICATION_FAILED = "AUTHENTICATION_FAILED"
    AUTHENTICATION_REQUIRED = "Authentication credentials are required"
    INSUFFICIENT_PERMISSIONS = "Insufficient permissions"


class TokenError(Enum):
    EXPIRED = "Token has expired"
    INVALID = "Invalid token"


class TokenField(Enum):
    SUB = "sub"
    ROLES = "roles"
    CLIENT_ID = "client_id"
    IAT = "iat"
    EXP = "exp"


ENCODE_TYPE = "utf-8"
