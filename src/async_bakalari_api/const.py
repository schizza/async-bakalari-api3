"""Constants."""

from enum import Enum
import logging
from typing import Any

from strenum import StrEnum

log = logging.getLogger(__name__)

REQUEST_TIMEOUT: int = 10


class Errors(StrEnum):
    """Returned errors."""

    INVALID_METHOD = "ID2084"
    INVALID_LOGIN = "ID2024"
    MISSING_LOGIN = "ID2059"
    ACCESS_TOKEN_EXPIRED = "ID2019"
    INVALID_TOKEN = "ID2004"
    REFRESH_TOKEN_EXPIRED = "ID2012"
    INVALID_REFRESH_TOKEN = "ID2003"
    REFRESH_TOKEN_REDEEMD = "ID2012"


class EndPoint(Enum):
    """List of endpoints."""

    VERSION = {"endpoint": "/api", "method": "get"}
    LOGIN = {"endpoint": "/api/login", "method": "post"}
    SCHOOL_LIST = {
        "endpoint": "https://sluzby.bakalari.cz/api/v1/municipality",
        "method": "get",
    }
    KOMENS_UNREAD = {
        "endpoint": "/api/3/komens/messages/received",
        "method": "post",
    }
    KOMENS_UNREAD_COUNT = {
        "endpoint": "/api/3/komens/messages/received/unread",
        "method": "get",
    }
    KOMENS_ATTACHMENT = {
        "endpoint": "/api/3/komens/attachment",
        "method": "get",
    }

    KOMENS_MARK_READ = {
        "endpoint": "/api/3/komens/message",
        "method": "put",
    }

    KOMENS_GET_SINGLE_MESSAGE = {
        "endpoint": "/api/3/komens/messages/received",
        "method": "get",
    }

    NOTICEBOARD_ALL = {
        "endpoint": "/api/3/komens/messages/noticeboard",
        "method": "post",
    }

    MARKS = {
        "endpoint": "/api/3/marks",
        "method": "get",
    }
    SIGN_MARKS = {
        "endpoint": "/api/3/marks/SetClassificationConfirmation",
        "method": "post",
    }
    TIMETABLE_ACTUAL = {
        "endpoint": "/api/3/timetable/actual",
        "method": "get",
    }
    TIMETABLE_PERMANENT = {
        "endpoint": "/api/3/timetable/permanent",
        "method": "get",
    }
    ABSENCE_STUDENT = {
        "endpoint": "/api/3/absence/student",
        "method": "get",
    }
    HOMEWORKS = {
        "endpoint": "/api/3/homeworks",
        "method": "get",
    }
    HOMEWORKS_COUNT_ACTUAL = {
        "endpoint": "/api/3/homeworks/count-actual",
        "method": "get",
    }
    HOMEWORKS_STUDENT_DONE = {
        "endpoint": "/api/3/homeworks",
        "method": "put",
    }
    EVENTS = {
        "endpoint": "/api/3/events",
        "method": "get",
    }
    EVENTS_MY = {
        "endpoint": "/api/3/events/my",
        "method": "get",
    }
    EVENTS_PUBLIC = {
        "endpoint": "/api/3/events/public",
        "method": "get",
    }
    USER = {
        "endpoint": "/api/3/user",
        "method": "get",
    }
    USER_STUDENT_AT_SCHOOL = {
        "endpoint": "/api/3/user/student-at-school",
        "method": "get",
    }
    LOGIN_TOKEN = {
        "endpoint": "/api/3/logintoken",
        "method": "get",
    }
    WEB_MODULES = {
        "endpoint": "/api/3/webmodule",
        "method": "get",
    }
    SUBSTITUTIONS = {
        "endpoint": "/api/3/substitutions",
        "method": "get",
    }
    SUBJECTS = {
        "endpoint": "/api/3/subjects",
        "method": "get",
    }
    SUBJECT_THEMES = {
        "endpoint": "/api/3/subjects/themes",
        "method": "get",
    }
    MARKS_MEASURES = {
        "endpoint": "/api/3/marks/measures",
        "method": "get",
    }
    MARKS_FINAL = {
        "endpoint": "/api/3/marks/final",
        "method": "get",
    }
    MARKS_COUNT_NEW = {
        "endpoint": "/api/3/marks/count-new",
        "method": "get",
    }
    MARKS_WHAT_IF = {
        "endpoint": "/api/3/marks/what-if",
        "method": "post",
    }
    PAYMENTS_CLASSFUND_SUMMARY = {
        "endpoint": "/api/3/payments/classfund/summary",
        "method": "get",
    }
    PAYMENTS_CLASSFUND = {
        "endpoint": "/api/3/payments/classfund",
        "method": "get",
    }
    PAYMENTS_CLASSFUND_INFO = {
        "endpoint": "/api/3/payments/classfund/paymentsinfo",
        "method": "get",
    }

    def get(self, key: str) -> Any:
        """Get key value."""
        if not (ret := self.value.get(key)):
            log.error(f"Requested key ({key}) is not valid. Check for spelling.")
            return False
        return ret

    @property
    def endpoint(self) -> str:
        """Endpoint property."""

        return self.get("endpoint")

    @property
    def method(self) -> str:
        """Method property."""
        return self.get("method")


class Token(StrEnum):
    """Token."""

    USER_ID = "bak:UserId"
    ACCESS_TOKEN = "access_token"
    REFRESH_TOKEN = "refresh_token"
    USERNAME = "username"
