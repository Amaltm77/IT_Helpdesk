from ticket_manager import TicketManager
from validators import (VALID_CATEGORIES, VALID_PRIORITIES, VALID_STATUSES,
                        validate_category, validate_description, validate_email,
                        validate_priority, validate_required, validate_status)


def menu(title, options):
    print(f"\n========== {title} ==========")
    for number, option in enumerate(options, 1):
        print(f"{number}. {option}")
    while True:
        value = input(f"Enter your choice (1-{len(options)}): ").strip()
        if value in [str(n) for n in range(1, len(options) + 1)]:
            return int(value)
        print("Invalid choice. Enter a listed number.")


def get_valid_input(prompt, validator):
    while True:
        try:
            return validator(input(prompt))
        except ValueError as error:
            print("Error:", error)


def display_tickets(tickets):
    if not tickets:
        print("No tickets found.")
        return
    print(f"Total Tickets: {len(tickets)}")
    for number, ticket in enumerate(tickets, 1):
        print(f"\nTicket {number} of {len(tickets)}")
        ticket.display_ticket()


def create_ticket(manager):
    print("\nCREATE TICKET | Use fictional details only")
    name = get_valid_input("Requester name: ",
                           lambda value: validate_required(value, "Requester Name"))
    email = get_valid_input("Requester email: ", validate_email)
    print("Categories:", ", ".join(VALID_CATEGORIES))
    category = get_valid_input("Category: ", validate_category)
    description = get_valid_input("Describe the issue: ", validate_description)
    print("Priorities:", ", ".join(VALID_PRIORITIES))
    priority = get_valid_input("Priority: ", validate_priority)
    assignee = input("Assign to (Enter to skip): ")
    ticket = manager.create_ticket(name, email, category, description, priority, assignee)
    print("Ticket created successfully!")
    ticket.display_ticket()


def select_ticket(manager):
    ticket = manager.find_ticket_by_id(input("Ticket ID: "))
    if ticket is None:
        print("Ticket not found.")
    else:
        ticket.display_ticket()
    return ticket


def search_tickets(manager):
    while True:
        choice = menu("SEARCH TICKETS", ["Ticket ID", "Requester name", "Email",
                                         "Return to main menu"])
        if choice == 4:
            return
        try:
            if choice == 1:
                select_ticket(manager)
            elif choice == 2:
                display_tickets(manager.search_by_name(input("Name or part of name: ")))
            else:
                display_tickets(manager.search_by_email(input("Email or part of email: ")))
        except ValueError as error:
            print("Error:", error)
        input("Press Enter to continue searching...")


def filter_tickets(manager):
    filters = [
        ("Status", VALID_STATUSES, manager.filter_by_status),
        ("Priority", VALID_PRIORITIES, manager.filter_by_priority),
        ("Category", VALID_CATEGORIES, manager.filter_by_category)
    ]
    while True:
        choice = menu("FILTER TICKETS", [row[0] for row in filters] + ["Return to main menu"])
        if choice == 4:
            return
        label, options, find = filters[choice - 1]
        print("Available values:", ", ".join(options))
        try:
            display_tickets(find(input(f"{label}: ")))
        except ValueError as error:
            print("Error:", error)
        input("Press Enter to continue filtering...")


def edit_value(label, validator):
    while True:
        value = input(f"{label}: ").strip()
        if not value:
            return None
        try:
            return validator(value)
        except ValueError as error:
            print("Error:", error)


def update_ticket(manager):
    ticket = select_ticket(manager)
    if ticket is None:
        return
    print("\nPress Enter to keep each current value.")
    print("Priorities:", ", ".join(VALID_PRIORITIES))
    priority = edit_value("Priority", validate_priority)
    print("Statuses:", ", ".join(VALID_STATUSES))
    status = edit_value("Status", validate_status)
    description = edit_value("Description", validate_description)
    assignee = input("Assignee (type - to clear): ").strip() or None
    if assignee == "-":
        assignee = ""
    updated = manager.update_ticket(ticket.ticket_id, priority=priority, status=status,
                                    description=description, assigned_to=assignee)
    if updated == ticket:
        print("No changes made.")
    else:
        print("Ticket updated.")
        updated.display_ticket()


def resolve_ticket(manager):
    ticket = select_ticket(manager)
    if ticket is None:
        return
    if ticket.status == "Resolved":
        print("Ticket already resolved.")
        return
    updated = manager.resolve_ticket(ticket.ticket_id)
    print("Ticket resolved.")
    updated.display_ticket()


def delete_ticket(manager):
    ticket = select_ticket(manager)
    if ticket is None:
        return
    answer = input(f"Delete {ticket.ticket_id}? Type YES to confirm: ")
    confirmed = answer.strip().casefold() == "yes"
    if manager.delete_ticket(ticket.ticket_id, confirmed=confirmed):
        print("Ticket deleted.")
    else:
        print("Deletion cancelled.")


def show_summary(manager):
    counts = manager.summary()
    print("\nTotal tickets:", counts["total"])
    print("Unresolved:", counts["total"] - counts["status"]["Resolved"])
    for field, labels in [("status", VALID_STATUSES), ("priority", VALID_PRIORITIES)]:
        print(f"\nBy {field}")
        for label in labels:
            print(f"  {label:<14} {counts[field][label]:>4}")


def main():
    try:
        manager = TicketManager()
    except (OSError, ValueError) as error:
        print("Could not open ticket storage:", error)
        return
    print("Existing Tickets:", len(manager.tickets))
    options = ["Create a new ticket", "View all tickets", "Search tickets",
               "Filter tickets", "Update ticket details", "Mark a ticket as resolved",
               "Delete a ticket", "View text summary", "Exit"]
    while True:
        choice = menu("IT HELPDESK", options)
        try:
            if choice == 1:
                create_ticket(manager)
            elif choice == 2:
                display_tickets(manager.tickets)
            elif choice == 3:
                search_tickets(manager)
                continue
            elif choice == 4:
                filter_tickets(manager)
                continue
            elif choice == 5:
                update_ticket(manager)
            elif choice == 6:
                resolve_ticket(manager)
            elif choice == 7:
                delete_ticket(manager)
            elif choice == 8:
                show_summary(manager)
            else:
                print("Exiting application...")
                return
        except PermissionError:
            print("Permission denied. Check write access to the data folder.")
        except (OSError, ValueError) as error:
            print("Operation failed:", error)
        input("\nPress Enter to return to the main menu...")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nExiting application...")
