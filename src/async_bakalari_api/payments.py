"""Module for working with the class fund (třídní fond) using Bakalari API v3.

The payments endpoints exist only when the school uses the Bakaláři module
Platby; other schools answer with an HTTP error.

* ``GET /api/3/payments/classfund/summary`` returns the current balance and the
  total spent for the student.
* ``GET /api/3/payments/classfund`` returns every income and expense grouped by
  month, newest month first unless ``sort=asc`` is requested.
  The optional ``search`` parameter filters the items by text and must not be
  empty, the server answers ``400 Bad Request`` otherwise.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
import logging
from types import TracebackType
from typing import Any, Literal, Self

from dateutil import parser as dt_parser

from .bakalari import Bakalari
from .const import EndPoint
from .exceptions import Ex

log = logging.getLogger(__name__)


def _format_amount(amount: float) -> str:
    """Format an amount in CZK the way the school office writes it."""
    text = f"{amount:,.2f}".replace(",", " ").replace(".", ",")
    return f"{text} Kč"


@dataclass(frozen=True)
class ClassFundSummary:
    """Current state of the student's class fund."""

    student_name_with_class: str
    balance: float = 0.0
    spent: float = 0.0

    def as_dict(self) -> dict[str, Any]:
        """Return the summary as a JSON-serialisable dict."""
        return {
            "student_name_with_class": self.student_name_with_class,
            "balance": self.balance,
            "spent": self.spent,
        }

    def format(self) -> str:
        """Return a human readable Czech summary."""
        return (
            f"{self.student_name_with_class}\n"
            f"zůstatek: {_format_amount(self.balance)}\n"
            f"utraceno: {_format_amount(self.spent)}"
        )

    def __str__(self) -> str:
        """Return the formatted summary."""
        return self.format()


@dataclass(frozen=True)
class PaymentInfo:
    """Bank details for sending money to the class fund.

    ``variable_symbol`` and ``specific_symbol`` are kept as strings because
    leading zeros matter in bank transfers.
    """

    instructions: str = ""
    bank_account: str = ""
    variable_symbol: str = ""
    specific_symbol: str = ""
    amount: float = 0.0
    message: str = ""

    def as_dict(self) -> dict[str, Any]:
        """Return the payment info as a JSON-serialisable dict."""
        return {
            "instructions": self.instructions,
            "bank_account": self.bank_account,
            "variable_symbol": self.variable_symbol,
            "specific_symbol": self.specific_symbol,
            "amount": self.amount,
            "message": self.message,
        }

    def format(self) -> str:
        """Return a human readable Czech summary."""
        lines = []
        if self.instructions:
            lines.append(self.instructions)
        lines.append(f"účet: {self.bank_account}")
        lines.append(f"variabilní symbol: {self.variable_symbol}")
        if self.specific_symbol:
            lines.append(f"specifický symbol: {self.specific_symbol}")
        if self.amount:
            lines.append(f"částka: {_format_amount(self.amount)}")
        if self.message:
            lines.append(f"zpráva: {self.message}")
        return "\n".join(lines)

    def __str__(self) -> str:
        """Return the formatted payment info."""
        return self.format()


@dataclass(frozen=True)
class ClassFundItem:
    """One income (positive amount) or expense (negative amount)."""

    description: str
    amount: float = 0.0
    date: date | None = None

    @property
    def is_income(self) -> bool:
        """Return True when money came into the fund."""
        return self.amount > 0

    @property
    def is_expense(self) -> bool:
        """Return True when money was spent from the fund."""
        return self.amount < 0

    def as_dict(self) -> dict[str, Any]:
        """Return the item as a JSON-serialisable dict."""
        return {
            "description": self.description,
            "amount": self.amount,
            "date": self.date.isoformat() if self.date else None,
            "is_income": self.is_income,
            "is_expense": self.is_expense,
        }


@dataclass(frozen=True)
class ClassFundMonth:
    """Items of one month together with the month balance from the server.

    ``date`` is the first day of the month.
    """

    date: date | None = None
    monthly_balance: float = 0.0
    items: list[ClassFundItem] = field(default_factory=list)

    @property
    def label(self) -> str:
        """Month label as ``YYYY-MM`` or an empty string."""
        return self.date.strftime("%Y-%m") if self.date else ""

    def as_dict(self) -> dict[str, Any]:
        """Return the month as a JSON-serialisable dict."""
        return {
            "date": self.date.isoformat() if self.date else None,
            "label": self.label,
            "monthly_balance": self.monthly_balance,
            "items": [item.as_dict() for item in self.items],
        }


@dataclass
class ClassFund:
    """Parsed response of the class fund list endpoint.

    ``months`` keeps the order sent by the server (newest first by default,
    oldest first with ``sort="asc"``).
    """

    months: list[ClassFundMonth] = field(default_factory=list)

    def items(self) -> list[ClassFundItem]:
        """Return every item as a flat list, newest first."""
        flat = [item for month in self.months for item in month.items]
        return sorted(flat, key=lambda item: item.date or date.min, reverse=True)

    def incomes(self) -> list[ClassFundItem]:
        """Return items with a positive amount, newest first."""
        return [item for item in self.items() if item.is_income]

    def expenses(self) -> list[ClassFundItem]:
        """Return items with a negative amount, newest first."""
        return [item for item in self.items() if item.is_expense]

    def between(
        self, date_from: date | datetime, date_to: date | datetime | None = None
    ) -> list[ClassFundItem]:
        """Return items within the inclusive day range, newest first."""
        start = date_from.date() if isinstance(date_from, datetime) else date_from
        if date_to is None:
            end = start
        else:
            end = date_to.date() if isinstance(date_to, datetime) else date_to
        if end < start:
            raise ValueError("`date_to` must be after or equal to `date_from`")
        return [
            item for item in self.items() if item.date and start <= item.date <= end
        ]

    @property
    def total_income(self) -> float:
        """Sum of all positive amounts."""
        return sum(item.amount for item in self.incomes())

    @property
    def total_expense(self) -> float:
        """Sum of all negative amounts (a negative number or zero)."""
        return sum(item.amount for item in self.expenses())

    def as_dict(self) -> dict[str, Any]:
        """Return the fund as a JSON-serialisable dict."""
        return {
            "total_income": self.total_income,
            "total_expense": self.total_expense,
            "months": [month.as_dict() for month in self.months],
        }

    def format(self) -> str:
        """Return a human readable Czech listing grouped by month."""
        if not self.months:
            return "Žádné platby."
        lines: list[str] = []
        for month in self.months:
            lines.append(
                f"{month.label or 'bez data'}  bilance: {_format_amount(month.monthly_balance)}"
            )
            for item in month.items:
                when = item.date.isoformat() if item.date else "          "
                lines.append(
                    f"  {when}  {_format_amount(item.amount):>14}  {item.description}"
                )
        return "\n".join(lines)

    def __str__(self) -> str:
        """Return the formatted listing."""
        return self.format()


class Payments:
    """Client for fetching and parsing the class fund endpoints."""

    def __init__(self, bakalari: Bakalari) -> None:
        """Initialize Payments client."""
        self.bakalari: Bakalari = bakalari
        self._last_summary: ClassFundSummary | None = None
        self._last_classfund: ClassFund | None = None
        self._last_payment_info: PaymentInfo | None = None

    async def __aenter__(self) -> Self:
        """Support usage as an async context manager."""
        await self.bakalari.__aenter__()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Close the underlying Bakalari session on context exit."""
        await self.bakalari.__aexit__(exc_type, exc, tb)

    async def fetch_summary(self) -> ClassFundSummary:
        """Fetch the current balance of the class fund.

        Raises:
            Ex.InvalidResponse: when the server does not return a JSON object.

        """
        log.debug("Fetching class fund summary")
        data = await self.bakalari.send_auth_request(
            EndPoint.PAYMENTS_CLASSFUND_SUMMARY
        )
        if not isinstance(data, dict):
            raise Ex.InvalidResponse(
                "Class fund summary endpoint returned "
                f"{type(data).__name__}, expected an object"
            )
        summary = self.parse_summary(data)
        self._last_summary = summary
        return summary

    async def fetch_payment_info(self) -> PaymentInfo:
        """Fetch the bank details for paying into the class fund.

        Raises:
            Ex.InvalidResponse: when the server does not return a JSON object.

        """
        log.debug("Fetching class fund payment info")
        data = await self.bakalari.send_auth_request(EndPoint.PAYMENTS_CLASSFUND_INFO)
        if not isinstance(data, dict):
            raise Ex.InvalidResponse(
                "Class fund payment info endpoint returned "
                f"{type(data).__name__}, expected an object"
            )
        info = self.parse_payment_info(data)
        self._last_payment_info = info
        return info

    def get_last_payment_info(self) -> PaymentInfo | None:
        """Return the last fetched payment info, if any."""
        return self._last_payment_info

    @staticmethod
    def parse_payment_info(data: dict[str, Any]) -> PaymentInfo:
        """Parse the raw ``paymentsinfo`` payload into a ``PaymentInfo``."""
        return PaymentInfo(
            instructions=_as_str(data.get("Instructions")),
            bank_account=_as_str(data.get("BankAccount")),
            variable_symbol=_as_str(data.get("VariableSymbol")),
            specific_symbol=_as_str(data.get("SpecificSymbol")),
            amount=_as_float(data.get("Amount")),
            message=_as_str(data.get("Message")),
        )

    async def fetch_classfund(
        self,
        sort: Literal["asc", "desc"] | None = None,
        search: str | None = None,
    ) -> ClassFund:
        """Fetch the incomes and expenses of the class fund grouped by month.

        Args:
            sort: ``"asc"`` for oldest first, ``"desc"`` for newest first.
                Without it the server returns newest first.
            search: text filter for the item descriptions, must not be empty.

        Raises:
            ValueError: when ``sort`` is not ``asc``/``desc`` or ``search`` is empty.
            Ex.InvalidResponse: when the server does not return a JSON object.

        """
        params: dict[str, str] = {}
        if sort is not None:
            if sort not in ("asc", "desc"):
                raise ValueError("`sort` must be 'asc' or 'desc'")
            params["sort"] = sort
        if search is not None:
            if not search.strip():
                raise ValueError("`search` must not be empty")
            params["search"] = search

        log.debug(f"Fetching class fund params={params}")
        data = await self.bakalari.send_auth_request(
            EndPoint.PAYMENTS_CLASSFUND, params=params or None
        )
        if not isinstance(data, dict):
            raise Ex.InvalidResponse(
                f"Class fund endpoint returned {type(data).__name__}, expected an object"
            )
        fund = self.parse_classfund(data)
        self._last_classfund = fund
        return fund

    def get_last_summary(self) -> ClassFundSummary | None:
        """Return the last fetched summary, if any."""
        return self._last_summary

    def get_last_classfund(self) -> ClassFund | None:
        """Return the last fetched class fund listing, if any."""
        return self._last_classfund

    @staticmethod
    def parse_summary(data: dict[str, Any]) -> ClassFundSummary:
        """Parse the raw summary payload; malformed amounts count as zero."""
        return ClassFundSummary(
            student_name_with_class=_as_str(data.get("StudentNameWithClass")),
            balance=_as_float(data.get("Balance")),
            spent=_as_float(data.get("Spent")),
        )

    @staticmethod
    def parse_classfund(data: dict[str, Any]) -> ClassFund:
        """Parse the raw class fund payload into a ``ClassFund``.

        Months and items that are not objects are skipped with a warning,
        malformed amounts count as zero and unparsable dates become ``None``.
        """
        months: list[ClassFundMonth] = []
        raw_months = data.get("MonthlyData")
        for raw in raw_months if isinstance(raw_months, list) else []:
            if not isinstance(raw, dict):
                log.warning("Skipping invalid class fund month %r", raw)
                continue
            items: list[ClassFundItem] = []
            raw_items = raw.get("Items")
            for item in raw_items if isinstance(raw_items, list) else []:
                if not isinstance(item, dict):
                    log.warning("Skipping invalid class fund item %r", item)
                    continue
                items.append(
                    ClassFundItem(
                        description=_as_str(item.get("Description")),
                        amount=_as_float(item.get("Amount")),
                        date=_parse_date(item.get("Date")),
                    )
                )
            months.append(
                ClassFundMonth(
                    date=_parse_date(raw.get("Date")),
                    monthly_balance=_as_float(raw.get("MonthlyBalance")),
                    items=items,
                )
            )
        return ClassFund(months=months)


def _parse_date(value: Any) -> date | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return dt_parser.parse(value).date()
    except (ValueError, OverflowError):
        return None


def _as_str(value: Any) -> str:
    return "" if value is None else str(value)


def _as_float(value: Any) -> float:
    """Coerce an API number to float; missing or malformed values count as zero."""
    if value is None or isinstance(value, bool):
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0
