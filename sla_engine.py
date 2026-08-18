from datetime import datetime

from database import (
    get_ticket,
    get_tickets,
    get_ticket_sla,
    save_ticket_history,
)

from notifications import (
    create_notification,
)


# ============================================================
# SLA CONFIGURATION
# ============================================================

SLA_APPROACHING_HOURS = 2


# ============================================================
# INTERNAL DATETIME PARSER
# ============================================================

def _parse_datetime(value):
    """
    Convert a datetime value into a datetime object.

    Supports:
        - datetime objects
        - ISO datetime strings

    Returns:
        datetime object or None
    """

    if not value:
        return None

    try:

        if isinstance(value, datetime):
            return value

        return datetime.fromisoformat(
            str(value)
        )

    except Exception:

        return None


# ============================================================
# SLA STATUS
# ============================================================

def get_sla_status(
    resolution_due,
    ticket_status=None,
):
    """
    Determine the current resolution SLA status.

    Returns:
        SLA Not Available
        Resolved
        SLA Breached
        SLA Approaching
        SLA On Track
    """

    # --------------------------------------------------------
    # Resolved ticket
    # --------------------------------------------------------

    if ticket_status == "Resolved":
        return "Resolved"

    # --------------------------------------------------------
    # No SLA information
    # --------------------------------------------------------

    if not resolution_due:
        return "SLA Not Available"

    # --------------------------------------------------------
    # Parse due time
    # --------------------------------------------------------

    due_time = _parse_datetime(
        resolution_due
    )

    if not due_time:
        return "SLA Not Available"

    # --------------------------------------------------------
    # Calculate remaining time
    # --------------------------------------------------------

    now = datetime.now()

    remaining_seconds = (
        due_time - now
    ).total_seconds()

    # --------------------------------------------------------
    # SLA breached
    # --------------------------------------------------------

    if remaining_seconds <= 0:

        return "SLA Breached"

    # --------------------------------------------------------
    # SLA approaching
    # --------------------------------------------------------

    remaining_hours = (
        remaining_seconds / 3600
    )

    if remaining_hours <= SLA_APPROACHING_HOURS:

        return "SLA Approaching"

    # --------------------------------------------------------
    # SLA healthy
    # --------------------------------------------------------

    return "SLA On Track"


# ============================================================
# SLA ICON
# ============================================================

def get_sla_icon(sla_status):
    """
    Return a visual icon for the SLA status.
    """

    if sla_status == "SLA On Track":
        return "🟢"

    if sla_status == "SLA Approaching":
        return "🟡"

    if sla_status == "SLA Breached":
        return "🔴"

    if sla_status == "Resolved":
        return "✅"

    return "⚪"


# ============================================================
# SLA DISPLAY TEXT
# ============================================================

def get_sla_display(sla_status):
    """
    Return a user-friendly SLA label.
    """

    icon = get_sla_icon(
        sla_status
    )

    return f"{icon} {sla_status}"


# ============================================================
# SLA REMAINING TIME
# ============================================================

def get_sla_remaining_text(
    resolution_due,
    ticket_status=None,
):
    """
    Return human-readable SLA remaining time.
    """

    if ticket_status == "Resolved":

        return "Ticket resolved"

    if not resolution_due:

        return "SLA unavailable"

    due_time = _parse_datetime(
        resolution_due
    )

    if not due_time:

        return "SLA unavailable"

    remaining_seconds = (
        due_time - datetime.now()
    ).total_seconds()

    # --------------------------------------------------------
    # Breached
    # --------------------------------------------------------

    if remaining_seconds <= 0:

        overdue_seconds = abs(
            remaining_seconds
        )

        overdue_minutes = int(
            overdue_seconds / 60
        )

        if overdue_minutes < 60:

            return (
                f"Overdue by "
                f"{overdue_minutes} minute(s)"
            )

        overdue_hours = (
            overdue_seconds / 3600
        )

        return (
            f"Overdue by "
            f"{overdue_hours:.1f} hour(s)"
        )

    # --------------------------------------------------------
    # Less than one hour
    # --------------------------------------------------------

    if remaining_seconds < 3600:

        remaining_minutes = int(
            remaining_seconds / 60
        )

        return (
            f"{remaining_minutes} minute(s) remaining"
        )

    # --------------------------------------------------------
    # More than one hour
    # --------------------------------------------------------

    remaining_hours = (
        remaining_seconds / 3600
    )

    return (
        f"{remaining_hours:.1f} hour(s) remaining"
    )


# ============================================================
# SLA DUE TIME FORMATTER
# ============================================================

def format_sla_due_time(due_time):
    """
    Convert an ISO datetime into a readable format.
    """

    if not due_time:

        return "Not available"

    parsed_time = _parse_datetime(
        due_time
    )

    if not parsed_time:

        return str(due_time)

    return parsed_time.strftime(
        "%d %b %Y, %I:%M %p"
    )


# ============================================================
# ESCALATION LEVEL
# ============================================================

def get_escalation_level(sla_status):
    """
    Determine the escalation level.

    Returns:
        Normal
        Warning
        Critical
    """

    if sla_status == "SLA Breached":

        return "Critical"

    if sla_status == "SLA Approaching":

        return "Warning"

    return "Normal"


# ============================================================
# ESCALATION ICON
# ============================================================

def get_escalation_icon(
    escalation_level
):
    """
    Return an icon based on escalation level.
    """

    if escalation_level == "Critical":

        return "🚨"

    if escalation_level == "Warning":

        return "⚠️"

    return "🟢"


# ============================================================
# ESCALATION MESSAGE
# ============================================================

def get_escalation_message(
    sla_status,
    ticket_status=None,
):
    """
    Generate an escalation message for the agent.
    """

    if ticket_status == "Resolved":

        return (
            "This ticket has been resolved. "
            "No SLA escalation is required."
        )

    if sla_status == "SLA Breached":

        return (
            "🚨 SLA BREACHED: This ticket has "
            "exceeded its resolution deadline. "
            "Immediate attention is required."
        )

    if sla_status == "SLA Approaching":

        return (
            "⚠️ SLA APPROACHING: This ticket is "
            "close to exceeding its resolution deadline. "
            "Prioritize resolution."
        )

    if sla_status == "SLA On Track":

        return (
            "🟢 SLA ON TRACK: The ticket is currently "
            "within its resolution SLA."
        )

    return (
        "⚪ SLA information is not available "
        "for this ticket."
    )


# ============================================================
# COMPLETE SLA ANALYSIS
# ============================================================

def analyze_sla(
    resolution_due,
    ticket_status=None,
):
    """
    Return a complete SLA analysis dictionary.

    Used by the Agent Workspace.
    """

    sla_status = get_sla_status(
        resolution_due,
        ticket_status,
    )

    escalation_level = get_escalation_level(
        sla_status
    )

    return {

        "status": sla_status,

        "display": get_sla_display(
            sla_status
        ),

        "remaining": get_sla_remaining_text(
            resolution_due,
            ticket_status,
        ),

        "due_time": format_sla_due_time(
            resolution_due
        ),

        "escalation_level": escalation_level,

        "escalation_icon": get_escalation_icon(
            escalation_level
        ),

        "escalation_message": get_escalation_message(
            sla_status,
            ticket_status,
        ),
    }


# ============================================================
# SLA EVENT DETECTION
# ============================================================

def get_sla_event_action(
    sla_status
):
    """
    Convert an SLA status into a history event.

    Returns:
        SLA Approaching
        SLA Breached
        None
    """

    if sla_status == "SLA Approaching":

        return "SLA Approaching"

    if sla_status == "SLA Breached":

        return "SLA Breached"

    return None


# ============================================================
# SLA NOTIFICATION
# ============================================================

def create_sla_notification(
    ticket_id,
    customer_email,
    sla_status,
):
    """
    Create an SLA notification for the customer.

    Returns:
        notification object or None
    """

    if not ticket_id:
        return None

    if not customer_email:
        return None

    if sla_status == "SLA Approaching":

        return create_notification(
            recipient_email=customer_email,
            notification_type="sla_approaching",
            title="⚠️ SLA Approaching",
            message=(
                f"Your support ticket {ticket_id} "
                "is approaching its resolution SLA deadline."
            ),
            ticket_id=ticket_id,
        )

    if sla_status == "SLA Breached":

        return create_notification(
            recipient_email=customer_email,
            notification_type="sla_breached",
            title="🚨 SLA Breached",
            message=(
                f"Your support ticket {ticket_id} "
                "has exceeded its resolution SLA deadline."
            ),
            ticket_id=ticket_id,
        )

    return None


# ============================================================
# CHECK EXISTING SLA HISTORY
# ============================================================

def _sla_event_already_recorded(
    ticket_id,
    action,
):
    """
    Check whether an SLA event has already been
    recorded in ticket history.

    This prevents duplicate SLA notifications
    and duplicate history entries.
    """

    if not ticket_id or not action:

        return False

    try:

        from database import get_ticket_history

        history = get_ticket_history(
            ticket_id
        )

        for event in history:

            if not event:
                continue

            existing_action = event[0]

            if existing_action == action:

                return True

    except Exception:

        return False

    return False


# ============================================================
# RECORD SLA EVENT
# ============================================================

def record_sla_event(
    ticket_id,
    sla_status,
):
    """
    Record an SLA event in ticket history.

    Prevents duplicate history entries.
    """

    action = get_sla_event_action(
        sla_status
    )

    if not action:

        return False

    if _sla_event_already_recorded(
        ticket_id,
        action,
    ):

        return False

    if sla_status == "SLA Approaching":

        details = (
            "Ticket is approaching its "
            "resolution SLA deadline."
        )

    elif sla_status == "SLA Breached":

        details = (
            "Ticket has exceeded its "
            "resolution SLA deadline."
        )

    else:

        details = (
            f"SLA status changed to "
            f"{sla_status}."
        )

    save_ticket_history(
        ticket_id,
        action,
        details,
    )

    return True


# ============================================================
# CHECK SINGLE TICKET SLA
# ============================================================

def check_ticket_sla(
    ticket_id,
):
    """
    Check the SLA status of a single ticket.

    This function:

        1. Gets ticket
        2. Gets SLA
        3. Calculates SLA status
        4. Records SLA events
        5. Creates notifications

    Returns a complete SLA analysis.
    """

    if not ticket_id:

        return {
            "ticket_id": ticket_id,
            "status": "SLA Not Available",
            "display": "⚪ SLA Not Available",
            "remaining": "SLA unavailable",
            "due_time": "Not available",
            "escalation_level": "Normal",
            "escalation_icon": "🟢",
            "escalation_message": (
                "SLA information is not available "
                "for this ticket."
            ),
        }

    # --------------------------------------------------------
    # GET TICKET
    # --------------------------------------------------------

    ticket = None

    try:

        # get_ticket expects database ID,
        # therefore first obtain tickets.

        tickets = get_tickets()

        for current_ticket in tickets:

            if current_ticket[1] == ticket_id:

                ticket = current_ticket

                break

    except Exception as error:

        return {
            "ticket_id": ticket_id,
            "status": "SLA Not Available",
            "display": "⚪ SLA Not Available",
            "remaining": "SLA unavailable",
            "due_time": "Not available",
            "escalation_level": "Normal",
            "escalation_icon": "🟢",
            "escalation_message": str(error),
        }

    if not ticket:

        return {
            "ticket_id": ticket_id,
            "status": "SLA Not Available",
            "display": "⚪ SLA Not Available",
            "remaining": "SLA unavailable",
            "due_time": "Not available",
            "escalation_level": "Normal",
            "escalation_icon": "🟢",
            "escalation_message": (
                "Ticket could not be found."
            ),
        }

    # --------------------------------------------------------
    # TICKET DATA
    # --------------------------------------------------------

    customer_email = ticket[3]

    ticket_status = ticket[8]

    # --------------------------------------------------------
    # GET SLA
    # --------------------------------------------------------

    sla = get_ticket_sla(
        ticket_id
    )

    if not sla:

        analysis = analyze_sla(
            None,
            ticket_status,
        )

        analysis["ticket_id"] = ticket_id

        return analysis

    # --------------------------------------------------------
    # SLA DATA
    # --------------------------------------------------------

    resolution_due = sla[2]

    # --------------------------------------------------------
    # ANALYZE SLA
    # --------------------------------------------------------

    analysis = analyze_sla(
        resolution_due,
        ticket_status,
    )

    analysis["ticket_id"] = ticket_id

    # --------------------------------------------------------
    # RESOLVED TICKET
    # --------------------------------------------------------

    if ticket_status == "Resolved":

        return analysis

    sla_status = analysis["status"]

    # --------------------------------------------------------
    # RECORD SLA EVENT
    # --------------------------------------------------------

    try:

        record_sla_event(
            ticket_id,
            sla_status,
        )

    except Exception as error:

        print(
            f"SLA history recording failed: {error}"
        )

    # --------------------------------------------------------
    # CUSTOMER NOTIFICATION
    # --------------------------------------------------------

    try:

        if sla_status in [
            "SLA Approaching",
            "SLA Breached",
        ]:

            if not _sla_event_already_recorded(
                ticket_id,
                get_sla_event_action(
                    sla_status
                ),
            ):

                create_sla_notification(
                    ticket_id,
                    customer_email,
                    sla_status,
                )

    except Exception as error:

        print(
            f"SLA notification creation failed: {error}"
        )

    return analysis


# ============================================================
# CHECK ALL TICKET SLAS
# ============================================================

def check_all_ticket_slas():
    """
    Check SLA status for every ticket.

    Returns:
        List of SLA analysis dictionaries.
    """

    results = []

    try:

        tickets = get_tickets()

    except Exception as error:

        return [
            {
                "status": "SLA Not Available",
                "error": str(error),
            }
        ]

    for ticket in tickets:

        if not ticket:
            continue

        ticket_id = ticket[1]

        try:

            analysis = check_ticket_sla(
                ticket_id
            )

            results.append(
                analysis
            )

        except Exception as error:

            results.append(
                {
                    "ticket_id": ticket_id,
                    "status": "SLA Not Available",
                    "display": "⚪ SLA Not Available",
                    "remaining": "SLA unavailable",
                    "due_time": "Not available",
                    "escalation_level": "Normal",
                    "escalation_icon": "🟢",
                    "escalation_message": str(error),
                }
            )

    return results


# ============================================================
# SLA SUMMARY
# ============================================================

def get_sla_summary():
    """
    Return a summary of SLA states across all tickets.
    """

    results = check_all_ticket_slas()

    summary = {
        "total": 0,
        "on_track": 0,
        "approaching": 0,
        "breached": 0,
        "resolved": 0,
        "unavailable": 0,
    }

    for result in results:

        status = result.get(
            "status"
        )

        if status == "SLA On Track":

            summary["on_track"] += 1

        elif status == "SLA Approaching":

            summary["approaching"] += 1

        elif status == "SLA Breached":

            summary["breached"] += 1

        elif status == "Resolved":

            summary["resolved"] += 1

        elif status == "SLA Not Available":

            summary["unavailable"] += 1

        else:

            continue

        summary["total"] += 1

    return summary


# ============================================================
# SLA MONITOR
# ============================================================

def run_sla_monitor():
    """
    Run the SLA monitoring process.

    This is the main function that can later be called
    from the Streamlit dashboard or a scheduled process.

    Returns:
        SLA monitoring results.
    """

    return check_all_ticket_slas()