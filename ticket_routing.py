# ============================================================
# SUPPORT TEAM ROUTING
# ============================================================

TEAM_MAPPING = {
    "Hardware": "Hardware Support",
    "Software": "Software Support",
    "Network": "Network Support",
    "Access": "Access Management",
    "Security": "Security Operations",
    "Other": "General Support",
}


def assign_ticket(category, priority):
    """
    Assign a support ticket to the appropriate
    support team based on category and priority.
    """

    team = TEAM_MAPPING.get(
        category,
        "General Support",
    )

    # --------------------------------------------------------
    # High-priority security incidents
    # --------------------------------------------------------

    if (
        category == "Security"
        and priority == "High"
    ):
        team = "Security Operations"

    # --------------------------------------------------------
    # High-priority network incidents
    # --------------------------------------------------------

    elif (
        category == "Network"
        and priority == "High"
    ):
        team = "Network Support"

    return team