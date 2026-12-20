from dataclasses import asdict, dataclass
from datetime import datetime
import re

from validators import (validate_category, validate_email, validate_priority,
                        validate_required, validate_status)


def timestamp():
    return datetime.now().isoformat(sep=" ", timespec="microseconds")


@dataclass
class Ticket:
    ticket_id: str
    requester_name: str
    requester_email: str
    category: str
    description: str
    priority: str
    status: str = "Open"
    assigned_to: str = ""
    created_at: str | None = None
    updated_at: str | None = None

    def __post_init__(self):
        self.ticket_id = validate_required(self.ticket_id, "Ticket ID").upper()
        if not re.fullmatch(r"TKT-[1-9][0-9]*", self.ticket_id):
            raise ValueError(f"Invalid ticket ID: {self.ticket_id}")
        self.requester_name = validate_required(self.requester_name, "Requester Name")
        self.requester_email = validate_email(self.requester_email)
        self.category = validate_category(self.category)
        # Older records may contain a short numeric description.
        self.description = validate_required(self.description, "Description")
        self.priority = validate_priority(self.priority)
        self.status = validate_status(self.status)
        if not isinstance(self.assigned_to, str):
            raise ValueError("Assigned To must be a string.")
        self.assigned_to = self.assigned_to.strip()
        if self.created_at is None:
            self.created_at = timestamp()
        if self.updated_at is None:
            self.updated_at = self.created_at
        for value in (self.created_at, self.updated_at):
            datetime.fromisoformat(validate_required(value, "Timestamp"))

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise ValueError("Each ticket must be a JSON object.")
        for field in ("ticket_id", "requester_name", "requester_email", "category",
                      "description", "priority", "status", "created_at", "updated_at"):
            if field not in data or data[field] is None:
                raise ValueError(f"Missing ticket field: {field}")
        try:
            return cls(**data)
        except TypeError as error:
            raise ValueError(f"Unexpected ticket fields. {error}") from error

    def display_ticket(self):
        print(f"\n--- {self.ticket_id} | {self.status} | {self.priority} ---")
        print("Requester   :", self.requester_name)
        print("Email       :", self.requester_email)
        print("Category    :", self.category)
        print("Description :", self.description)
        print("Assigned to :", self.assigned_to or "Unassigned")
        print("Created at  :", self.created_at)
        print("Updated at  :", self.updated_at)
