from ai_service import classify_ticket


test_tickets = [
    (
        "Unable to connect to company Wi-Fi",
        "I cannot connect to the corporate Wi-Fi from my laptop. "
        "I already restarted my laptop and tried reconnecting."
    ),

    (
        "Laptop screen is broken",
        "My laptop screen is physically damaged and I cannot "
        "use the display properly."
    ),

    (
        "Application keeps crashing",
        "The finance application crashes every time I try "
        "to open a report."
    ),

    (
        "Cannot access company portal",
        "I am unable to access the employee portal even though "
        "my internet connection is working."
    ),

    (
        "Suspicious login detected",
        "I received an alert about a login from an unknown "
        "location and I did not perform the login."
    ),
]


for subject, description in test_tickets:

    print("\n" + "=" * 60)

    print(f"Subject: {subject}")

    result = classify_ticket(
        f"""
Subject: {subject}

Description:
{description}
"""
    )

    print(
        f"Category: {result['category']}"
    )

    print(
        f"Priority: {result['priority']}"
    )

    print(
        f"Summary: {result['summary']}"
    )