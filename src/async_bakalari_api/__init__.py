"""Async client to communicate with Bakalari API v3."""

from .absence import Absence, AbsenceReport
from .bakalari import Bakalari
from .bakalari_demo import main
from .datastructure import Credentials, Schools
from .events import Event, EventList, Events, EventScope
from .exceptions import Ex
from .final_marks import CertificateTerms, FinalMarks
from .homeworks import Homeworks
from .komens import Komens
from .logger_api import configure_logging
from .marks import Marks, PredictedMark, WhatIfResult
from .measures import MeasureList, Measures
from .payments import ClassFund, ClassFundSummary, PaymentInfo, Payments
from .subjects import SubjectList, Subjects, SubjectThemes
from .substitutions import SubstitutionReport, Substitutions
from .timetable import Timetable
from .user import User, UserInfo

__all__ = [
    "Absence",
    "AbsenceReport",
    "Bakalari",
    "CertificateTerms",
    "ClassFund",
    "ClassFundSummary",
    "Credentials",
    "Event",
    "EventList",
    "EventScope",
    "Events",
    "Ex",
    "FinalMarks",
    "Homeworks",
    "Komens",
    "Marks",
    "MeasureList",
    "Measures",
    "PaymentInfo",
    "PredictedMark",
    "Payments",
    "Schools",
    "SubjectList",
    "SubjectThemes",
    "Subjects",
    "SubstitutionReport",
    "Substitutions",
    "Timetable",
    "User",
    "UserInfo",
    "WhatIfResult",
    "configure_logging",
    "main",
]
