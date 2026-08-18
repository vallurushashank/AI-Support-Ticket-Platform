# ============================================================
# AUTOMATIC TICKET ASSIGNMENT ENGINE
# ============================================================

CATEGORY_TEAM_MAPPING = {
    "Hardware": "Hardware Support",
    "Software": "Software Support",
    "Network": "Network Support",
    "Access": "Access Management",
    "Security": "Security Team",
    "Other": "General Support",
}


# ============================================================
# GET TEAM FOR CATEGORY
# ============================================================

def get_team_for_category(category):
    """
    Determine the appropriate support team
    based on the ticket category.
    """

    if not category:
        return "General Support"

    return CATEGORY_TEAM_MAPPING.get(
        category,
        "General Support",
    )


# ============================================================
# ASSIGN TICKET
# ============================================================

def assign_ticket(ticket_id, category):
    """
    Return the support team that should handle
    the ticket.
    """

    team = get_team_for_category(
        category
    )

    return {
        "ticket_id": ticket_id,
        "assigned_team": team,
        "category": category,
    }


# ============================================================
# ASSIGNMENT REASON
# ============================================================

def get_assignment_reason(category, assigned_team):
    """
    Explain why the ticket was routed
    to the selected team.
    """

    if not category:
        return (
            "No ticket category was available. "
            "The ticket was routed to General Support."
        )

    return (
        f"Ticket category '{category}' was automatically "
        f"routed to {assigned_team}."
    )