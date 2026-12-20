import re

VALID_CATEGORIES = ("Hardware", "Software", "Network", "Account", "Other")
VALID_PRIORITIES = ("Low", "Medium", "High", "Critical")
VALID_STATUSES = ("Open", "In Progress", "Waiting", "Resolved")


def validate_required(value, field_name):
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string.")
    if not value.strip():
        raise ValueError(f"{field_name} cannot be blank.")
    return value.strip()


def validate_email(email):
    email = validate_required(email, "Email")
    label = r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
    pattern = rf"[A-Za-z0-9._%+-]+@(?:{label}\.)+[A-Za-z]{{2,}}"
    if (not re.fullmatch(pattern, email) or email.startswith(".")
            or ".." in email or ".@" in email):
        raise ValueError("Invalid email address.")
    return email


def validate_choice(value, field_name, options):
    value = validate_required(value, field_name)
    for option in options:
        if value.casefold() == option.casefold():
            return option
    raise ValueError(f"Invalid {field_name.lower()}. Allowed values: {', '.join(options)}")


def validate_category(value):
    return validate_choice(value, "Category", VALID_CATEGORIES)


def validate_priority(value):
    return validate_choice(value, "Priority", VALID_PRIORITIES)


def validate_status(value):
    return validate_choice(value, "Status", VALID_STATUSES)


def validate_description(value):
    value = validate_required(value, "Description")
    if not any(character.isalpha() for character in value):
        raise ValueError("Describe the issue using words, for example 'Keyboard stuck'.")
    return value
