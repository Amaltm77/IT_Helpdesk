import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from models import Ticket

DATA_DIR = Path(__file__).resolve().parent / "data"
FILE_PATH = DATA_DIR / "tickets.json"


def write_json(path, data):
    """Finish writing a temporary file before replacing the destination."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(data, stream, indent=4, ensure_ascii=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def check_ids(tickets):
    seen = set()
    for ticket in tickets:
        if ticket.ticket_id in seen:
            raise ValueError(f"Duplicate ticket ID: {ticket.ticket_id}")
        seen.add(ticket.ticket_id)


def save_tickets(tickets, file_path=FILE_PATH):
    check_ids(tickets)
    write_json(file_path, [ticket.to_dict() for ticket in tickets])


def load_tickets(file_path=FILE_PATH):
    path = Path(file_path)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        text = ""
    if not text.strip():
        save_tickets([], path)
        return []
    try:
        records = json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid JSON at line {error.lineno}, column {error.colno}. "
                         "Original file preserved.") from error
    if not isinstance(records, list):
        raise ValueError("Expected a JSON list of tickets.")
    tickets = []
    for position, record in enumerate(records, 1):
        try:
            tickets.append(Ticket.from_dict(record))
        except ValueError as error:
            raise ValueError(f"Invalid ticket at position {position}: {error}") from error
    check_ids(tickets)
    return tickets


def read_last_id(path):
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return 1000
    if type(value) is not int or value < 1000:
        raise ValueError(f"Invalid ticket counter in {path.name}.")
    return value
