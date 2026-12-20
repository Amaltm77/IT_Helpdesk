import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import main
from ticket_manager import TicketManager


class HelpdeskTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "data" / "tickets.json"
        self.manager = TicketManager(self.path)
        self.fields = dict(requester_name="Arun Kumar", requester_email="arun@example.com",
                           category="hardware", description="Keyboard stuck", priority="high")

    def create(self, **changes):
        return self.manager.create_ticket(**(self.fields | changes))

    def restart(self):
        return TicketManager(self.path)

    def test_missing_file(self):
        self.assertEqual(json.loads(self.path.read_text()), [])

    def test_empty_and_whitespace(self):
        for value in ["", "  \n "]:
            self.path.write_text(value)
            self.assertEqual(self.restart().tickets, [])
            self.assertEqual(json.loads(self.path.read_text()), [])

    def test_malformed_and_bad_structure_preserved(self):
        for value in ['[{"broken":', '{}', '[{"ticket_id":"TKT-1001"}]']:
            self.path.write_text(value)
            with self.assertRaises(ValueError):
                self.restart()
            self.assertEqual(self.path.read_text(), value)

    def test_create_valid_and_reload(self):
        ticket = self.create()
        self.assertEqual(ticket.ticket_id, "TKT-1001")
        self.assertEqual(ticket.status, "Open")
        self.assertEqual(self.restart().tickets, [ticket])

    def test_blank_requester(self):
        with self.assertRaisesRegex(ValueError, "blank"):
            self.create(requester_name="   ")
        self.assertEqual(self.restart().tickets, [])

    def test_invalid_priority(self):
        with self.assertRaisesRegex(ValueError, "Low, Medium, High, Critical"):
            self.create(priority="UrgentX")
        self.assertEqual(self.manager.generate_ticket_id(), "TKT-1001")

    def test_invalid_inputs(self):
        for changes in [dict(category="Printer"), dict(description="1"),
                        dict(requester_email="bad"), dict(description=" ")]:
            with self.assertRaises(ValueError):
                self.create(**changes)

    def test_unknown_id(self):
        self.assertIsNone(self.manager.find_ticket_by_id("TKT-9999"))
        with patch("builtins.input", return_value="TKT-9999"), redirect_stdout(io.StringIO()) as out:
            main.select_ticket(self.manager)
        self.assertIn("Ticket not found", out.getvalue())
        with self.assertRaises(ValueError):
            self.manager.update_ticket("TKT-9999", priority="Low")
        with self.assertRaises(ValueError):
            self.manager.resolve_ticket("TKT-9999")
        with self.assertRaises(ValueError):
            self.manager.delete_ticket("TKT-9999", confirmed=True)

    def test_update_status_and_restart(self):
        first = self.create()
        with patch("ticket_manager.timestamp", return_value="2099-01-01 12:00:00"):
            self.manager.update_ticket(first.ticket_id, status="in progress")
        saved = self.restart().tickets[0]
        self.assertEqual(saved.status, "In Progress")
        self.assertEqual(first.created_at, saved.created_at)
        self.assertNotEqual(first.updated_at, saved.updated_at)

    def test_edit_and_clear_assignee(self):
        ticket = self.create()
        updated = self.manager.update_ticket(ticket.ticket_id, description="Keys stuck",
                                              priority="Critical", assigned_to="Kim")
        self.assertEqual(self.restart().tickets[0], updated)
        self.manager.update_ticket(ticket.ticket_id, assigned_to="")
        self.assertEqual(self.restart().tickets[0].assigned_to, "")

    def test_legacy_description_preserved(self):
        record = self.create().to_dict()
        record["description"] = "1"
        record["created_at"] = "2026-12-19 01:23:43"
        self.path.write_text(json.dumps([record]))
        self.assertEqual(self.restart().resolve_ticket(record["ticket_id"]).description, "1")

    def test_decline_deletion(self):
        original = self.create()
        with patch("builtins.input", side_effect=[original.ticket_id, "No"]), redirect_stdout(io.StringIO()) as out:
            main.delete_ticket(self.manager)
        self.assertIn(original.requester_name, out.getvalue())
        self.assertIn("cancelled", out.getvalue())
        self.assertEqual(self.restart().tickets, [original])

    def test_confirm_delete_and_no_id_reuse(self):
        original = self.create()
        with patch("builtins.input", side_effect=[original.ticket_id, "YES"]), redirect_stdout(io.StringIO()):
            main.delete_ticket(self.manager)
        manager = self.restart()
        self.assertEqual(manager.tickets, [])
        self.assertEqual(manager.create_ticket(**self.fields).ticket_id, "TKT-1002")

    def test_duplicate_rejected(self):
        record = self.create().to_dict()
        self.path.write_text(json.dumps([record, record]))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.restart()

    def test_search_and_filters(self):
        ticket = self.create()
        self.create(requester_name="Alan", priority="Medium", category="Software")
        self.assertEqual(self.manager.find_ticket_by_id(" tkt-1001 "), ticket)
        self.assertEqual(self.manager.search_by_name("KUM"), [ticket])
        self.assertEqual(len(self.manager.search_by_email("@EXAM")), 2)
        self.assertEqual(self.manager.filter_by_priority("HIGH"), [ticket])
        self.assertEqual(self.manager.filter_by_category("hardware"), [ticket])
        self.assertEqual(self.manager.filter_by_status("Waiting"), [])
        with self.assertRaises(ValueError):
            self.manager.filter_by_status("Closed")

    def test_resolve_and_summary(self):
        ticket = self.create()
        self.manager.resolve_ticket(ticket.ticket_id)
        counts = self.restart().summary()
        self.assertEqual((counts["total"], counts["status"]["Resolved"], counts["priority"]["High"]), (1, 1, 1))

    def test_permission_failure_preserves_original(self):
        ticket = self.create()
        with patch("storage.os.replace", side_effect=PermissionError("Denied")):
            with self.assertRaises(PermissionError):
                self.manager.resolve_ticket(ticket.ticket_id)
        self.assertEqual(self.manager.tickets, [ticket])
        self.assertEqual(self.restart().tickets, [ticket])

    def test_full_menu(self):
        answers = ["bad", "2", "", "1", "Arun", "arun@example.com", "Hardware",
                   "Key stuck", "High", "", "", "3", "2", "ar", "", "4",
                   "4", "1", "open", "", "4", "5", "tkt-1001", "Medium",
                   "Waiting", "", "Kim", "", "6", "TKT-1001", "", "8", "",
                   "7", "TKT-1001", "No", "", "9"]
        with patch("main.TicketManager", return_value=self.manager), patch(
                "builtins.input", side_effect=answers), redirect_stdout(io.StringIO()) as out:
            main.main()
        for expected in ["Invalid choice", "No tickets found", "Ticket updated",
                         "Ticket resolved", "Unresolved: 0", "Deletion cancelled", "Exiting"]:
            self.assertIn(expected, out.getvalue())
        self.assertEqual(self.restart().tickets[0].status, "Resolved")


if __name__ == "__main__":
    unittest.main()
