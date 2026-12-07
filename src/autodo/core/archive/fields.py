"""Document types, money parsing and the ``document.extract_fields`` workload (ARC-001, ARC-003).

Amounts arrive as decimal text and become integer minor units with an ISO 4217 currency; no
floats anywhere (constitution P10).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from autodo.core.assistant.keys import FactKey, ValueType
from autodo.core.llm.workloads import (
    Mode,
    Policy,
    Profile,
    WithoutLocalRedaction,
    Workload,
    confidence_schema,
)
from autodo.ports.archive import DocumentFields

DOCUMENT_KIND = "document"
DOC_TYPES = ("invoice", "receipt", "contract", "statement", "policy", "letter", "other")
OTHER = "other"
CONTRACT = "contract"
FILED_FROM = "filed_from"
FILE = "archive.file"
TEXT_LIMIT = 4000
BODY_KEY = "body"
CONTRACT_END = "contract.end_date"
CONTRACT_LEAD_DAYS = 60
RENEWAL_LABEL = "Decide on renewal"
AMOUNT = re.compile(r"^\d{1,12}(\.\d{1,2})?$")
CURRENCY = re.compile(r"^[A-Z]{3}$")
TITLE_MAX = 200
COUNTERPARTY_MAX = 200
LOW_CONFIDENCE = "low confidence"


class FieldRejected(Exception):
    """A field value that breaks ARC-001. The message names the field and is user-facing."""


CONTRACT_KEY = FactKey(
    CONTRACT_END,
    ValueType.DATE,
    lead_days=CONTRACT_LEAD_DAYS,
    module="archive",
    label=RENEWAL_LABEL,
)


def minor_units(amount: str, currency: str) -> int:
    """``123.45`` ``EUR`` → ``12345``; anything else is refused (P10)."""
    text = amount.strip()
    if not AMOUNT.match(text):
        raise FieldRejected("the amount is not a number like 123.45")
    if not CURRENCY.match(currency.strip()):
        raise FieldRejected("the currency is not a three-letter code like EUR")
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise FieldRejected("the amount is not a number like 123.45") from None
    return int(value * 100)


def amount_text(minor: int | None) -> str:
    if minor is None:
        return ""
    return f"{Decimal(minor) / 100:.2f}"


def _date(raw: Any, what: str) -> date | None:
    text = str(raw or "").strip()
    if not text:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise FieldRejected(f"the {what} is not a date (use YYYY-MM-DD)") from None


def _text(raw: Any, limit: int, what: str) -> str | None:
    text = " ".join(str(raw or "").split())
    if len(text) > limit:
        raise FieldRejected(f"the {what} has at most {limit} characters")
    return text or None


def check_fields(raw: dict[str, Any]) -> DocumentFields:
    """Fields from a form or an answer, as text; refuses what breaks ARC-001."""
    doc_type = str(raw.get("type") or OTHER).strip()
    if doc_type not in DOC_TYPES:
        raise FieldRejected("the type is not one of " + ", ".join(DOC_TYPES))
    amount = str(raw.get("amount") or "").strip()
    currency = str(raw.get("currency") or "").strip().upper()
    minor = minor_units(amount, currency) if amount else None
    return DocumentFields(
        doc_type,
        _text(raw.get("title"), TITLE_MAX, "title") or "",
        _date(raw.get("date"), "date"),
        _text(raw.get("counterparty"), COUNTERPARTY_MAX, "counterparty"),
        minor,
        currency if minor is not None else None,
        _date(raw.get("end_date"), "end date"),
    )


def fields_dict(f: DocumentFields) -> dict[str, Any]:
    """The fields as the workload answers them, for eval cases (ARC-005)."""
    return {
        "type": f.doc_type,
        "title": f.title,
        "date": f.date.isoformat() if f.date else "",
        "counterparty": f.counterparty or "",
        "amount": amount_text(f.amount_minor),
        "currency": f.currency or "",
        "end_date": f.end_date.isoformat() if f.end_date else "",
    }


@dataclass(frozen=True, slots=True)
class Extracted:
    fields: DocumentFields
    review: str | None
    folder: str = ""
    """The answered folder path, resolved against the tree when filed (ARC-008)."""
    supersedes: int | None = None
    """The earlier document the answer says this one supersedes (ARC-011)."""


def interpret(output: dict[str, Any], threshold_pm: int) -> Extracted:
    """An answer becomes fields, or ``other`` with ``needs review`` (ARC-003.b)."""
    confidence = round(float(output.get("confidence", 0)) * 1000)
    if confidence < threshold_pm:
        return Extracted(DocumentFields(), LOW_CONFIDENCE)
    try:
        found = check_fields(output)
    except FieldRejected as exc:
        return Extracted(DocumentFields(), str(exc))
    raw = output.get("supersedes")
    supersedes = raw if isinstance(raw, int) and not isinstance(raw, bool) else None
    return Extracted(found, None, str(output.get("folder") or "")[:400], supersedes)


_SUMMARY = {
    "type": "object",
    "properties": {
        "from": {"type": "string"},
        "subject": {"type": "string"},
        "date": {"type": "string"},
        "text": {"type": "string"},
    },
    "required": ["from", "subject", "date", "text"],
}

DOCUMENT_EXTRACT_FIELDS = Workload(
    name="document.extract_fields",
    description=(
        "Reads the type, title, date, counterparty, amount and end date of a filed document."
    ),
    instructions=(
        "A document was filed from a mail. Choose its type: invoice, receipt, contract, "
        "statement, policy, letter or other. Give a short title, its date (YYYY-MM-DD), the "
        "counterparty (the company or person it is from), the amount as a decimal like 123.45 "
        "with a three-letter currency for invoices and receipts, and for contracts the date the "
        "contract ends or renews. Leave a field empty when the document doesn't say. "
        "Choose the folder it belongs in from `folders` (paths like `Insurance / Car`); you may "
        "name one new folder under an existing one, or leave it empty. When the document "
        "replaces one of the `earlier` documents (a renewed contract or policy, a newer "
        "version), give that document's id as `supersedes`."
    ),
    input_schema={
        "type": "object",
        "properties": {
            "source": _SUMMARY,
            "file": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "type": {"type": "string"},
                    "text": {"type": "string"},
                },
                "required": ["name", "type", "text"],
            },
            "scope_context": {"type": "string"},
            "folders": {"type": "array", "items": {"type": "string"}},
            "earlier": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer"},
                        "title": {"type": "string"},
                        "type": {"type": "string"},
                        "date": {"type": "string"},
                    },
                    "required": ["id", "title", "type", "date"],
                },
            },
        },
        "required": ["source", "file", "scope_context"],
        "additionalProperties": False,
    },
    output_schema=confidence_schema(
        {
            "type": {"type": "string", "enum": list(DOC_TYPES)},
            "title": {"type": "string"},
            "date": {"type": "string"},
            "counterparty": {"type": "string"},
            "amount": {"type": "string"},
            "currency": {"type": "string"},
            "end_date": {"type": "string"},
            "folder": {"type": "string"},
            "supersedes": {"type": "integer"},
        },
        ["type", "title"],
    ),
    profile=Profile.IDENTIFIERS_AND_ENTITIES,
    default_policy=Policy(
        Mode.LOCAL_FIRST, threshold_pm=700, without_local_redaction=WithoutLocalRedaction.SEND
    ),
    context_tokens=2000,
    min_quality_pm=800,
    eval_fields=("type", "amount", "currency", "end_date"),
    correction_fields=(
        "type",
        "title",
        "date",
        "counterparty",
        "amount",
        "currency",
        "end_date",
        "folder",
    ),
)

TAXONOMY_MIN, TAXONOMY_MAX = 3, 12

ARCHIVE_TAXONOMY = Workload(
    name="archive.taxonomy",
    description="Proposes the top-level folders of an area's archive when it has none yet.",
    instructions=(
        "An area of someone's admin is about to get its first filed document, and its archive "
        "has no folders yet. Propose 3 to 12 short top-level folder names that suit what the "
        "area is about, as described in `scope_context`. Use plain names without slashes, "
        "in the language of the description. The document types it will hold are listed in "
        "`types`."
    ),
    input_schema={
        "type": "object",
        "properties": {
            "scope_context": {"type": "string"},
            "types": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["scope_context", "types"],
        "additionalProperties": False,
    },
    output_schema=confidence_schema(
        {"folders": {"type": "array", "items": {"type": "string"}}}, ["folders"]
    ),
    profile=Profile.IDENTIFIERS_AND_ENTITIES,
    default_policy=Policy(
        Mode.LOCAL_FIRST, threshold_pm=700, without_local_redaction=WithoutLocalRedaction.SEND
    ),
    context_tokens=1000,
    min_quality_pm=800,
    eval_fields=("folders",),
)
