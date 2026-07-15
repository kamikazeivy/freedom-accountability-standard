"""Parsers for user-initiated SMS/call-log exports.

These are the only path by which SMS/call data enters Archivist — there is no
live READ_SMS/READ_CALL_LOG capture (see docs/ARCHITECTURE.md). Input formats:

- SMS: the XML format produced by the widely-used "SMS Backup & Restore" app
  (`<smses><sms address=".." date=".." type=".." body=".." /></smses>`), which
  is the de facto standard export format on Android.
- Call log: a CSV with header `number,name,type,date,duration_seconds`, the
  shape produced by most call-log export tools; `date` is epoch millis.
"""

import csv
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from defusedxml import ElementTree as ET
from io import StringIO

CALL_TYPE_MAP = {"1": "incoming", "2": "outgoing", "3": "missed", "4": "voicemail", "5": "rejected", "6": "blocked"}


@dataclass
class SmsMessage:
    date: datetime
    type_: str  # inbound | outbound
    body: str


@dataclass
class SmsThread:
    address: str
    messages: list[SmsMessage] = field(default_factory=list)

    @property
    def last_message_at(self) -> datetime | None:
        if not self.messages:
            return None
        return max(m.date for m in self.messages)

    def as_searchable_text(self) -> str:
        lines = [f"[{m.date.isoformat()}] {m.type_}: {m.body}" for m in self.messages]
        return "\n".join(lines)

    def to_json_bytes(self) -> bytes:
        payload = {
            "address": self.address,
            "messages": [
                {"date": m.date.isoformat(), "type": m.type_, "body": m.body} for m in self.messages
            ],
        }
        return json.dumps(payload, ensure_ascii=False).encode("utf-8")


@dataclass
class CallRecord:
    number: str
    name: str | None
    direction: str
    timestamp: datetime
    duration_seconds: int

    def as_searchable_text(self) -> str:
        who = self.name or self.number
        return f"{self.direction} call with {who} ({self.number}) for {self.duration_seconds}s at {self.timestamp.isoformat()}"

    def to_json_bytes(self) -> bytes:
        payload = {
            "number": self.number,
            "name": self.name,
            "direction": self.direction,
            "timestamp": self.timestamp.isoformat(),
            "duration_seconds": self.duration_seconds,
        }
        return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def parse_sms_backup_xml(raw: bytes) -> list[SmsThread]:
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        raise ValueError(f"Not a valid SMS Backup & Restore XML file: {exc}") from exc

    threads: dict[str, SmsThread] = {}
    for sms in root.findall("sms"):
        address = sms.get("address", "unknown")
        date_ms = sms.get("date")
        body = sms.get("body", "")
        msg_type = sms.get("type")  # 1 = received, 2 = sent

        if not date_ms:
            continue
        when = datetime.fromtimestamp(int(date_ms) / 1000, tz=timezone.utc)
        type_label = "outbound" if msg_type == "2" else "inbound"

        thread = threads.setdefault(address, SmsThread(address=address))
        thread.messages.append(SmsMessage(date=when, type_=type_label, body=body))

    if not threads:
        raise ValueError("No <sms> elements found in the uploaded file.")

    return list(threads.values())


def parse_call_log_csv(raw: bytes) -> list[CallRecord]:
    text = raw.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(StringIO(text))

    required = {"number", "type", "date"}
    if reader.fieldnames is None or not required.issubset({f.strip().lower() for f in reader.fieldnames}):
        raise ValueError(
            "Call log CSV must have at least these columns: number, type, date "
            "(optional: name, duration_seconds)."
        )

    records: list[CallRecord] = []
    for row in reader:
        row = {k.strip().lower(): v for k, v in row.items()}
        try:
            timestamp = datetime.fromtimestamp(int(row["date"]) / 1000, tz=timezone.utc)
        except (ValueError, TypeError):
            continue

        direction = CALL_TYPE_MAP.get(str(row.get("type", "")).strip(), "unknown")
        duration = 0
        try:
            duration = int(row.get("duration_seconds") or 0)
        except ValueError:
            duration = 0

        records.append(
            CallRecord(
                number=row.get("number", "unknown"),
                name=row.get("name") or None,
                direction=direction,
                timestamp=timestamp,
                duration_seconds=duration,
            )
        )

    if not records:
        raise ValueError("No parseable rows found in the uploaded call log CSV.")

    return records
