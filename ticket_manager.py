from collections import Counter
from pathlib import Path

from models import Ticket, timestamp
from storage import FILE_PATH, load_tickets, read_last_id, save_tickets, write_json
from validators import (validate_category, validate_description, validate_priority,
                        validate_required, validate_status)


class TicketManager:
    def __init__(self, file_path=FILE_PATH):
        self.file_path = Path(file_path)
        self.counter_path = self.file_path.with_suffix(".last-id.json")
        self.tickets = load_tickets(self.file_path)
        highest = max((int(t.ticket_id[4:]) for t in self.tickets), default=1000)
        self.last_id = max(highest, read_last_id(self.counter_path))

    def generate_ticket_id(self):
        return f"TKT-{self.last_id + 1}"

    def _save(self, tickets):
        save_tickets(tickets, self.file_path)
        self.tickets = tickets

    def create_ticket(self, requester_name, requester_email, category,
                      description, priority, assigned_to=""):
        ticket = Ticket(self.generate_ticket_id(), requester_name, requester_email,
                        category, validate_description(description), priority,
                        assigned_to=assigned_to)
        self._save(self.tickets + [ticket])
        self.last_id += 1
        return ticket

    def find_ticket_by_id(self, ticket_id):
        key = validate_required(ticket_id, "Ticket ID").upper()
        for ticket in self.tickets:
            if ticket.ticket_id == key:
                return ticket
        return None

    def _require_ticket(self, ticket_id):
        ticket = self.find_ticket_by_id(ticket_id)
        if ticket is None:
            raise ValueError("Ticket not found.")
        return ticket

    def search_by_name(self, name):
        key = validate_required(name, "Requester Name").casefold()
        return [t for t in self.tickets if key in t.requester_name.casefold()]

    def search_by_email(self, email):
        key = validate_required(email, "Email").casefold()
        return [t for t in self.tickets if key in t.requester_email.casefold()]

    def filter_by_status(self, status):
        status = validate_status(status)
        return [t for t in self.tickets if t.status == status]

    def filter_by_priority(self, priority):
        priority = validate_priority(priority)
        return [t for t in self.tickets if t.priority == priority]

    def filter_by_category(self, category):
        category = validate_category(category)
        return [t for t in self.tickets if t.category == category]

    def update_ticket(self, ticket_id, *, priority=None, status=None,
                      description=None, assigned_to=None):
        old = self._require_ticket(ticket_id)
        data = old.to_dict()
        if priority is not None:
            data["priority"] = validate_priority(priority)
        if status is not None:
            data["status"] = validate_status(status)
        if description is not None:
            data["description"] = validate_description(description)
        if assigned_to is not None:
            data["assigned_to"] = assigned_to

        # Validate a copy so that invalid edits leave the original untouched.
        new = Ticket.from_dict(data)
        if new == old:
            return old
        new.updated_at = timestamp()
        self._save([new if t is old else t for t in self.tickets])
        return new

    def resolve_ticket(self, ticket_id):
        return self.update_ticket(ticket_id, status="Resolved")

    def delete_ticket(self, ticket_id, *, confirmed=False):
        ticket = self._require_ticket(ticket_id)
        if confirmed is not True:
            return False
        # Remember the highest ID before removing any records, including old imports.
        write_json(self.counter_path, self.last_id)
        self._save([t for t in self.tickets if t is not ticket])
        return True

    def summary(self):
        return {
            "total": len(self.tickets),
            "status": Counter(t.status for t in self.tickets),
            "priority": Counter(t.priority for t in self.tickets)
        }
