"""Document types, money parsing and the ``document.extract_fields`` workload (ARC-001, ARC-003).

For an invoice or receipt the answer also holds a direction and VAT lines (ARC-013), which the
archive keeps with the document for the ``vat`` module.

Amounts arrive as decimal text and become integer minor units of their ISO 4217 currency, through
the ledger's money parsing (LED-009); no floats anywhere (constitution P10).
"""

from __future__ import annotations

import contextlib
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from autodo.core.assistant.keys import FactKey, ValueType
from autodo.core.events.extract import EVENTS_SCHEMA
from autodo.core.events.extract import INSTRUCTIONS as EVENT_INSTRUCTIONS
from autodo.core.ledger import money
from autodo.core.ledger.money import MoneyRejected
from autodo.core.llm.workloads import (
    Workload,
    confidence_schema,
)
from autodo.core.vat import VATABLE, Direction, Kind, parse_rate
from autodo.ports.archive import DocumentFields

DOCUMENT_KIND = "document"
DOC_TYPES = ("invoice", "receipt", "contract", "statement", "policy", "letter", "manual", "other")
OTHER = "other"
CONTRACT = "contract"
FILED_FROM = "filed_from"
FILE = "archive.file"
TEXT_LIMIT = 4000
BODY_KEY = "body"
CONTRACT_END = "contract.end_date"
CONTRACT_LEAD_DAYS = 60
RENEWAL_LABEL = "Decide on renewal"
RENEWAL_LABEL_NL = "Beslissen over verlengen"
AMOUNT = re.compile(r"^\d{1,12}(\.\d{1,4})?$")
SIGNED = re.compile(r"^-?\d{1,12}(\.\d{1,4})?$")
VAT_LINES_MAX = 20
CURRENCY = re.compile(r"^[A-Z]{3}$")
TITLE_MAX = 200
COUNTERPARTY_MAX = 200
LOW_CONFIDENCE = "low confidence"
ITEM_MAX = 200
ITEM_KIND_MAX = 40
ITEM_TYPES = ("invoice", "receipt", "manual")
"""The types whose answer may name the thing they are about (ARC-032)."""
WARRANTY_TYPES = ("invoice", "receipt")
POLICY = "policy"
CONTRACT_TYPES = (CONTRACT, POLICY)
"""Papers that count as a contract; a policy is one of kind ``insurance`` (SUB-011)."""
CONTRACT_KINDS = ("energy", "phone", "internet", "insurance", "other")
UTILITY_KINDS = ("energy", "phone", "internet")
"""Contracts that get Compare offers instead of Decide on renewal (ARC-004, SUB-013)."""
AFTER_TERM = ("monthly", "renews")
NOTICE_MAX = 40
FOR_MAX = 5


class FieldRejected(Exception):
    """A field value that breaks ARC-001. The message names the field and is user-facing."""


CONTRACT_KEY = FactKey(
    CONTRACT_END,
    ValueType.DATE,
    lead_days=CONTRACT_LEAD_DAYS,
    module="archive",
    label=RENEWAL_LABEL,
    dutch=RENEWAL_LABEL_NL,
)


def minor_units(amount: str, currency: str) -> int:
    """``123.45`` ``EUR`` → ``12345``, ``1500`` ``JPY`` → ``1500``; anything else is refused (P10).

    The ledger's money parsing (LED-009) does the work: the currency's own decimals, and a
    significant digit beyond them or an unknown currency is refused, never rounded (ARC-003.e).
    """
    text = amount.strip()
    if not AMOUNT.match(text):
        raise FieldRejected("the amount is not a number like 123.45")
    if not CURRENCY.match(currency.strip()):
        raise FieldRejected("the currency is not a three-letter code like EUR")
    try:
        return money.to_minor(text, currency)
    except MoneyRejected as exc:
        raise FieldRejected(f"the amount is refused: {exc}") from None


def amount_text(minor: int | None, currency: str | None) -> str:
    """``1500`` ``JPY`` → ``1500``; two decimals for a currency that isn't known (any longer)."""
    if minor is None:
        return ""
    try:
        return money.to_text(minor, currency or "")
    except MoneyRejected:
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
        "amount": amount_text(f.amount_minor, f.currency),
        "currency": f.currency or "",
        "end_date": f.end_date.isoformat() if f.end_date else "",
    }


def signed_minor(amount: str, currency: str) -> int:
    """``-12.50`` ``EUR`` → ``-1250``, ``110`` ``JPY`` → ``110``; a credit note's lines are
    negative (VAT-003). Parsed as money in ``currency`` (LED-009), so a VAT line is in the same
    minor units as its document's amount (ARC-013); no floats (P10).
    """
    text = str(amount).strip()
    if not SIGNED.match(text):
        raise FieldRejected(f"the VAT amount {text!r} is not a number like 123.45")
    try:
        return money.to_minor(text, currency)
    except MoneyRejected as exc:
        raise FieldRejected(f"the VAT amount {text!r} is refused: {exc}") from None


def interpret_vat(output: dict[str, Any], currency: str | None) -> dict[str, Any] | None:
    """The answer's direction and VAT lines as minor units of ``currency``, the document's, and
    basis points (ARC-013).

    ``None`` when the answer holds none; ``{"error": ...}`` when they can't be read.
    """
    direction, raw = output.get("direction"), output.get("vat_lines")
    if not direction and not raw:
        return None
    if direction not in {d.value for d in Direction}:
        return {"error": "the answer gives no direction (sales or purchase)"}
    if not isinstance(raw, list) or not raw or len(raw) > VAT_LINES_MAX:  # pyright: ignore[reportUnknownArgumentType]
        return {"error": "the answer gives no VAT lines"}
    if currency is None:
        return {"error": "the answer gives VAT lines but no currency"}
    lines: list[dict[str, Any]] = []
    try:
        for entry in raw:  # pyright: ignore[reportUnknownVariableType]
            if not isinstance(entry, dict):
                return {"error": "a VAT line is not an object"}
            line: dict[str, Any] = entry  # pyright: ignore[reportUnknownVariableType]
            kind = str(line.get("kind") or "")
            if kind not in {k.value for k in Kind}:
                return {"error": f"the VAT kind {kind!r} is not known"}
            lines.append(
                {
                    "rate_bp": parse_rate(str(line.get("rate") or "")),
                    "kind": kind,
                    "net": signed_minor(str(line.get("net") or ""), currency),
                    "vat": signed_minor(str(line.get("vat") or "0"), currency),
                }
            )
    except (ValueError, FieldRejected) as exc:
        return {"error": str(exc)}
    return {"direction": str(direction), "lines": lines}


@dataclass(frozen=True, slots=True)
class Extracted:
    fields: DocumentFields
    review: str | None
    folder: str = ""
    """The answered folder path, resolved against the tree when filed (ARC-008)."""
    supersedes: int | None = None
    """The earlier document the answer says this one supersedes (ARC-024)."""
    vat: dict[str, Any] | None = None
    """The direction and VAT lines of an invoice or receipt (ARC-013)."""
    item: dict[str, str] | None = None
    """The durable good it is about: ``name``, ``kind`` and a stated ``until`` (ARC-032)."""
    terms: dict[str, Any] | None = None
    """A contract's terms (SUB-011): ``kind``, and as stated ``notice``, ``after``, ``monthly``
    with ``currency``, ``device_paid_off`` and ``for``."""


def interpret_item(output: dict[str, Any], doc_type: str) -> dict[str, str] | None:
    """The thing a paper is about, when it names a durable good; a date that does not parse is
    left out, the rest kept (ARC-032)."""
    if doc_type not in ITEM_TYPES:
        return None
    name = " ".join(str(output.get("item") or "").split())[:ITEM_MAX]
    if not name:
        return None
    found = {"name": name, "kind": " ".join(str(output.get("item_kind") or "").split())}
    found["kind"] = found["kind"][:ITEM_KIND_MAX]
    until = str(output.get("warranty_until") or "").strip()
    if until and doc_type in WARRANTY_TYPES:
        with contextlib.suppress(ValueError):
            found["until"] = date.fromisoformat(until).isoformat()
    return found


def contract_kind(doc_type: str, terms: dict[str, Any] | None) -> str | None:
    """A contract's kind: a policy is ``insurance``, a contract its stated kind or ``other``."""
    if doc_type == POLICY:
        return "insurance"
    if doc_type != CONTRACT:
        return None
    kind = (terms or {}).get("kind")
    return kind if kind in CONTRACT_KINDS else "other"


def is_utility(doc_type: str, terms: dict[str, Any] | None) -> bool:
    """Energy, phone and internet contracts get Compare offers (SUB-013), not ARC-004."""
    return contract_kind(doc_type, terms) in UTILITY_KINDS


def interpret_terms(output: dict[str, Any], doc_type: str) -> dict[str, Any] | None:
    """The terms of a contract or policy; a value that does not parse is dropped alone (SUB-011)."""
    if doc_type not in CONTRACT_TYPES:
        return None
    raw_kind = str(output.get("contract_kind") or "").strip().lower()
    terms: dict[str, Any] = {
        "kind": contract_kind(doc_type, {"kind": raw_kind}),
    }
    notice = " ".join(str(output.get("notice") or "").split())
    if notice:
        terms["notice"] = notice[:NOTICE_MAX]
    after = str(output.get("after_term") or "").strip().lower()
    if after in AFTER_TERM:
        terms["after"] = after
    amount = str(output.get("monthly_amount") or "").strip()
    currency = str(output.get("monthly_currency") or output.get("currency") or "").strip().upper()
    if amount:
        with contextlib.suppress(FieldRejected):
            terms["monthly"] = minor_units(amount, currency)
            terms["currency"] = currency
    paid = str(output.get("device_paid_off") or "").strip()
    if paid and terms["kind"] == "phone":
        with contextlib.suppress(ValueError):
            terms["device_paid_off"] = date.fromisoformat(paid).isoformat()
    raw_for = output.get("for")
    names: list[str] = []
    if isinstance(raw_for, list):
        for entry in raw_for[:FOR_MAX]:  # pyright: ignore[reportUnknownVariableType]
            name = " ".join(str(entry).split())[:ITEM_MAX]  # pyright: ignore[reportUnknownArgumentType]
            if name and name.lower() not in {n.lower() for n in names}:
                names.append(name)
    if names:
        terms["for"] = names
    return terms


def interpret(output: dict[str, Any], threshold_pm: int) -> Extracted:
    """An answer becomes fields, or ``other`` with ``needs review``, keeping its folder
    (ARC-003.b, ARC-039)."""
    confidence = round(float(output.get("confidence", 0)) * 1000)
    folder = str(output.get("folder") or "")[:400]
    if confidence < threshold_pm:
        # The fields are dropped, the folder is kept: it is cheap to correct (ARC-039).
        return Extracted(DocumentFields(), LOW_CONFIDENCE, folder)
    try:
        found = check_fields(output)
    except FieldRejected as exc:
        return Extracted(DocumentFields(), str(exc), folder)
    raw = output.get("supersedes")
    supersedes = raw if isinstance(raw, int) and not isinstance(raw, bool) else None
    vat = interpret_vat(output, found.currency) if found.doc_type in VATABLE else None
    item = interpret_item(output, found.doc_type)
    terms = interpret_terms(output, found.doc_type)
    return Extracted(found, None, folder, supersedes, vat, item, terms)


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
        "statement, policy, letter, manual or other. Give a short title, its date (YYYY-MM-DD), "
        "the counterparty (the company or person it is from), the amount as a decimal like 123.45"
        " with a three-letter currency for invoices and receipts, and for contracts the date the "
        "contract ends or renews. Leave a field empty when the document doesn't say. Always give "
        "the `folder` it belongs in: a path from `folders` (paths like `Insurance / Car`), or one"
        " new folder, under one of those or at the top when none fits or `folders` is empty (like"
        " `Insurance / Travel` or `Bills`). Leave it empty only when you cannot tell what the "
        "document is. When the document replaces one of the `earlier` documents (a renewed "
        "contract or policy, a newer version), give that document's id as `supersedes`. For an "
        "invoice or receipt, also give its `direction`: `sales` when the area described in "
        "`scope_context` issued it, `purchase` when the area received it; and its `vat_lines`, "
        "one per VAT rate and kind, each with the `rate` (like 21%), the `kind` (`domestic`; "
        "`reverse charge` when the VAT is shifted to the buyer within the country; `EU` or "
        "`outside EU` for trade across borders), the `net` amount and the `vat` amount on the "
        "document as decimals like 100.00 (negative on a credit note, 0.00 when the document "
        "charges no VAT). When an invoice, a receipt or a manual is about a durable good someone "
        "keeps for years (an appliance, a computer, a phone, furniture, a bike, a tool), give "
        "that thing as `item`, a short name with its brand like `Bosch dishwasher`, and its "
        "`item_kind`, one word like `appliance`. Leave `item` empty for food, travel, bills, "
        "services, subscriptions and things used up. When an invoice or receipt states until when"
        " the warranty runs, give that date as `warranty_until` (YYYY-MM-DD). For a contract or a "
        "policy, give its `contract_kind` (`energy` for gas or electricity, `phone` for a mobile "
        "plan, `internet` for internet or TV, `insurance`, else `other`); the `end_date` is the "
        "end of its fixed term. Give as stated: the `notice` period as short text like `30 days`"
        ", `after_term` (`monthly` when it then runs on month by month, `renews` when it renews "
        "for another term), the `monthly_amount` it costs as a decimal with its "
        "`monthly_currency`, for a phone plan with a handset the date the handset is paid off as"
        " `device_paid_off` (YYYY-MM-DD), and in `for` the names of the people it is for or, for"
        " energy or internet, the address it supplies. "
        + EVENT_INSTRUCTIONS.format(source="document").replace(
            " When a todo prepares for an event, give the todo's position in `todos` (from 0) "
            "as the event's `todo`.",
            "",
        )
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
            "direction": {"type": "string", "enum": [d.value for d in Direction]},
            "vat_lines": {
                "type": "array",
                "maxItems": VAT_LINES_MAX,
                "items": {
                    "type": "object",
                    "properties": {
                        "rate": {"type": "string"},
                        "kind": {"type": "string", "enum": [k.value for k in Kind]},
                        "net": {"type": "string"},
                        "vat": {"type": "string"},
                    },
                    "required": ["rate", "kind", "net", "vat"],
                },
            },
            "events": EVENTS_SCHEMA,
            "item": {"type": "string"},
            "item_kind": {"type": "string"},
            "warranty_until": {"type": "string"},
            "contract_kind": {"type": "string", "enum": list(CONTRACT_KINDS)},
            "notice": {"type": "string"},
            "after_term": {"type": "string", "enum": list(AFTER_TERM)},
            "monthly_amount": {"type": "string"},
            "monthly_currency": {"type": "string"},
            "device_paid_off": {"type": "string"},
            "for": {"type": "array", "maxItems": FOR_MAX, "items": {"type": "string"}},
        },
        ["type", "title"],
    ),
    context_tokens=2000,
    eval_fields=(
        "type",
        "amount",
        "currency",
        "end_date",
        "direction",
        "vat_lines",
        "events",
        "item",
        "contract_kind",
        "device_paid_off",
    ),
)

TAXONOMY_MIN, TAXONOMY_MAX = 3, 12
OTHER_FOLDERS_MAX = 50
"""How many folder names of other areas the first folders of an area may reuse (ARC-041)."""

ARCHIVE_TAXONOMY = Workload(
    name="archive.taxonomy",
    description="Proposes the top-level folders of an area's archive when it has none yet.",
    instructions=(
        "An area of someone's admin is about to get its first filed document, and its archive "
        "has no folders yet. Propose 3 to 12 short top-level folder names that suit what the "
        "area is about, as described in `scope_context`. Use plain names without slashes, "
        "in the language of the description. The document types it will hold are listed in "
        "`types`. `other_folders` holds the folder names of the person's other areas: where one "
        "means the same as a folder you propose, use that name exactly."
    ),
    input_schema={
        "type": "object",
        "properties": {
            "scope_context": {"type": "string"},
            "types": {"type": "array", "items": {"type": "string"}},
            "other_folders": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["scope_context", "types", "other_folders"],
        "additionalProperties": False,
    },
    output_schema=confidence_schema(
        {"folders": {"type": "array", "items": {"type": "string"}}}, ["folders"]
    ),
    context_tokens=1000,
    eval_fields=("folders",),
)
