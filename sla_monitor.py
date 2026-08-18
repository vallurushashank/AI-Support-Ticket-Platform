from datetime import datetime

from sla_engine import (
    check_all_ticket_slas,
    check_ticket_sla,
    get_sla_summary,
)

from database import (
    get_ticket,
    get_tickets,
    get_ticket_assignment,
)

# ------------------------------------------------------------
# Notification integration
# ------------------------------------------------------------

try:

    from notifications import (
        create_notification,
        get_user_notifications,
    )

    NOTIFICATIONS_AVAILABLE = True

except ImportError:

    NOTIFICATIONS_AVAILABLE = False


# ============================================================
# SLA MONITOR
# ============================================================

def run_sla_monitor():
    """
    Run the SLA monitoring process for all tickets.

    Returns:
        List of SLA analysis dictionaries.
    """

    try:

        results = check_all_ticket_slas()

        if not results:
            return []

        return results

    except Exception:

        return []


# ============================================================
# SLA NOTIFICATION DUPLICATE CHECK
# ============================================================

def _notification_already_exists(
    recipient_email,
    notification_type,
    ticket_id,
):
    """
    Check whether an unread notification already exists
    for the same recipient, notification type and ticket.

    This prevents the same SLA notification from being
    created repeatedly during Streamlit reruns.
    """

    if not NOTIFICATIONS_AVAILABLE:
        return False

    if not recipient_email:
        return False

    try:

        notifications = get_user_notifications(
            recipient_email
        )

    except Exception:

        return False

    for notification in notifications:

        if not notification:
            continue

        if (
            notification.get(
                "notification_type"
            )
            == notification_type
            and notification.get(
                "ticket_id"
            )
            == ticket_id
            and not notification.get(
                "read",
                False,
            )
        ):

            return True

    return False


# ============================================================
# CREATE SLA NOTIFICATIONS
# ============================================================

def create_sla_notifications(
    recipient_email,
    results=None,
):
    """
    Create notifications for SLA events.

    Notifications are generated for:

        - SLA Breached
        - SLA Approaching

    Duplicate unread notifications for the same
    ticket/event are prevented.

    Args:
        recipient_email:
            Email address receiving the notification.

        results:
            Optional SLA result list.

            If omitted, SLA monitoring runs automatically.

    Returns:
        List of newly created notifications.
    """

    if not recipient_email:

        return []

    if not NOTIFICATIONS_AVAILABLE:

        return []

    if results is None:

        results = run_sla_monitor()

    if not results:

        return []

    created_notifications = []

    for result in results:

        if not result:
            continue

        ticket_id = result.get(
            "ticket_id"
        )

        if not ticket_id:
            continue

        status = result.get(
            "status",
            "SLA Not Available",
        )

        # ====================================================
        # SLA BREACHED
        # ====================================================

        if status == "SLA Breached":

            notification_type = (
                "SLA_BREACHED"
            )

            # ------------------------------------------------
            # Prevent duplicate unread notification
            # ------------------------------------------------

            if _notification_already_exists(
                recipient_email=recipient_email,
                notification_type=notification_type,
                ticket_id=ticket_id,
            ):

                continue

            notification = create_notification(

                recipient_email=recipient_email,

                notification_type=notification_type,

                title="🚨 SLA Breached",

                message=(
                    f"Ticket {ticket_id} has breached "
                    "its SLA and requires immediate attention."
                ),

                ticket_id=ticket_id,
            )

            if notification:

                created_notifications.append(
                    notification
                )

        # ====================================================
        # SLA APPROACHING
        # ====================================================

        elif status == "SLA Approaching":

            notification_type = (
                "SLA_APPROACHING"
            )

            # ------------------------------------------------
            # Prevent duplicate unread notification
            # ------------------------------------------------

            if _notification_already_exists(
                recipient_email=recipient_email,
                notification_type=notification_type,
                ticket_id=ticket_id,
            ):

                continue

            remaining = result.get(
                "remaining",
                "limited time remaining",
            )

            notification = create_notification(

                recipient_email=recipient_email,

                notification_type=notification_type,

                title="⚠️ SLA Approaching",

                message=(
                    f"Ticket {ticket_id} is approaching "
                    f"its SLA deadline. "
                    f"Remaining: {remaining}."
                ),

                ticket_id=ticket_id,
            )

            if notification:

                created_notifications.append(
                    notification
                )

    return created_notifications


# ============================================================
# PROCESS SLA NOTIFICATIONS
# ============================================================

def process_sla_notifications(
    recipient_email
):
    """
    Run SLA monitoring and create any required
    notifications for a specific user.

    This function is useful from main.py after
    the current user has been authenticated.
    """

    if not recipient_email:

        return []

    results = run_sla_monitor()

    return create_sla_notifications(
        recipient_email=recipient_email,
        results=results,
    )


# ============================================================
# SLA DASHBOARD DATA
# ============================================================

def get_sla_dashboard_data(
    recipient_email=None,
):
    """
    Return complete SLA dashboard information.

    Includes:

        - Summary statistics
        - All SLA results
        - Approaching tickets
        - Breached tickets
        - Resolved tickets
        - On-track tickets
        - Unavailable tickets
        - Newly created notifications

    Args:
        recipient_email:
            Optional email address.

            If provided, SLA notifications will be created
            for that user.
    """

    results = run_sla_monitor()

    # --------------------------------------------------------
    # Create notifications if a recipient was supplied
    # --------------------------------------------------------

    notifications = []

    if recipient_email:

        notifications = create_sla_notifications(
            recipient_email=recipient_email,
            results=results,
        )

    # --------------------------------------------------------
    # SLA summary
    # --------------------------------------------------------

    try:

        summary = get_sla_summary()

    except Exception:

        summary = {
            "total": 0,
            "on_track": 0,
            "approaching": 0,
            "breached": 0,
            "resolved": 0,
            "unavailable": 0,
        }

    # --------------------------------------------------------
    # Categorize SLA results
    # --------------------------------------------------------

    on_track = []

    approaching = []

    breached = []

    resolved = []

    unavailable = []

    for result in results:

        if not result:
            continue

        status = result.get(
            "status",
            "SLA Not Available",
        )

        if status == "SLA On Track":

            on_track.append(result)

        elif status == "SLA Approaching":

            approaching.append(result)

        elif status == "SLA Breached":

            breached.append(result)

        elif status == "Resolved":

            resolved.append(result)

        else:

            unavailable.append(result)

    return {

        "summary": summary,

        "results": results,

        "on_track": on_track,

        "approaching": approaching,

        "breached": breached,

        "resolved": resolved,

        "unavailable": unavailable,

        "notifications": notifications,
    }


# ============================================================
# TICKET LOOKUP
# ============================================================

def get_ticket_by_ticket_id(
    ticket_id
):
    """
    Find a ticket using its public ticket ID.

    Example:
        INC-1001

    Based on the existing database implementation,
    ticket[1] is treated as the public ticket ID.
    """

    if not ticket_id:

        return None

    try:

        tickets = get_tickets()

    except Exception:

        return None

    if not tickets:

        return None

    for ticket in tickets:

        if not ticket:
            continue

        try:

            if (
                len(ticket) > 1
                and ticket[1] == ticket_id
            ):

                return ticket

        except Exception:

            continue

    return None


# ============================================================
# TICKET + SLA INFORMATION
# ============================================================

def _build_sla_ticket_item(
    sla_result
):
    """
    Convert an SLA result into a complete ticket/SLA object.

    Returns:

        {
            "ticket": ticket,
            "ticket_id": ticket_id,
            "assigned_team": assigned_team,
            "sla": sla_result,
        }

    or None if the ticket cannot be found.
    """

    if not sla_result:
        return None

    ticket_id = sla_result.get(
        "ticket_id"
    )

    if not ticket_id:
        return None

    ticket = get_ticket_by_ticket_id(
        ticket_id
    )

    if not ticket:
        return None

    try:

        assigned_team = get_ticket_assignment(
            ticket_id
        )

    except Exception:

        assigned_team = None

    if not assigned_team:

        assigned_team = "Unassigned"

    return {
        "ticket": ticket,
        "ticket_id": ticket_id,
        "assigned_team": assigned_team,
        "sla": sla_result,
    }


# ============================================================
# BREACHED TICKETS
# ============================================================

def get_breached_tickets():
    """
    Return all tickets whose SLA has been breached.

    Each result includes:

        - Ticket
        - Ticket ID
        - Assigned team
        - SLA information
    """

    dashboard_data = get_sla_dashboard_data()

    breached_tickets = []

    for sla_result in dashboard_data["breached"]:

        item = _build_sla_ticket_item(
            sla_result
        )

        if item:

            breached_tickets.append(
                item
            )

    return breached_tickets


# ============================================================
# APPROACHING TICKETS
# ============================================================

def get_approaching_tickets():
    """
    Return all tickets whose SLA is approaching.

    Each result includes:

        - Ticket
        - Ticket ID
        - Assigned team
        - SLA information
    """

    dashboard_data = get_sla_dashboard_data()

    approaching_tickets = []

    for sla_result in dashboard_data["approaching"]:

        item = _build_sla_ticket_item(
            sla_result
        )

        if item:

            approaching_tickets.append(
                item
            )

    return approaching_tickets


# ============================================================
# ON-TRACK TICKETS
# ============================================================

def get_on_track_tickets():
    """
    Return all tickets currently within their SLA.
    """

    dashboard_data = get_sla_dashboard_data()

    on_track_tickets = []

    for sla_result in dashboard_data["on_track"]:

        item = _build_sla_ticket_item(
            sla_result
        )

        if item:

            on_track_tickets.append(
                item
            )

    return on_track_tickets


# ============================================================
# RESOLVED TICKETS
# ============================================================

def get_resolved_sla_tickets():
    """
    Return tickets whose SLA monitoring status
    is Resolved.
    """

    dashboard_data = get_sla_dashboard_data()

    resolved_tickets = []

    for sla_result in dashboard_data["resolved"]:

        item = _build_sla_ticket_item(
            sla_result
        )

        if item:

            resolved_tickets.append(
                item
            )

    return resolved_tickets


# ============================================================
# ALL ACTIVE SLA TICKETS
# ============================================================

def get_active_sla_tickets():
    """
    Return all active tickets with SLA information.

    Resolved tickets are excluded.
    """

    dashboard_data = get_sla_dashboard_data()

    active_tickets = []

    for sla_result in dashboard_data["results"]:

        if not sla_result:
            continue

        status = sla_result.get(
            "status",
            "SLA Not Available",
        )

        if status == "Resolved":

            continue

        item = _build_sla_ticket_item(
            sla_result
        )

        if item:

            active_tickets.append(
                item
            )

    return active_tickets


# ============================================================
# SINGLE TICKET SLA
# ============================================================

def get_ticket_sla_status(
    ticket_id
):
    """
    Return the latest SLA analysis for one ticket.
    """

    if not ticket_id:

        return {
            "ticket_id": ticket_id,
            "status": "SLA Not Available",
            "display": "⚪ SLA Not Available",
            "remaining": "SLA unavailable",
            "escalation_level": "Normal",
            "escalation_icon": "🟢",
        }

    try:

        result = check_ticket_sla(
            ticket_id
        )

        if result:

            return result

    except Exception:

        pass

    return {
        "ticket_id": ticket_id,
        "status": "SLA Not Available",
        "display": "⚪ SLA Not Available",
        "remaining": "SLA unavailable",
        "escalation_level": "Normal",
        "escalation_icon": "🟢",
    }


# ============================================================
# SLA STATISTICS
# ============================================================

def get_sla_statistics():
    """
    Return simplified SLA statistics.

    Example:

        {
            "total": 10,
            "on_track": 5,
            "approaching": 2,
            "breached": 1,
            "resolved": 2,
            "unavailable": 0,
            "active": 8,
            "attention_required": 3
        }
    """

    try:

        summary = get_sla_summary()

    except Exception:

        summary = {}

    total = summary.get(
        "total",
        0,
    )

    on_track = summary.get(
        "on_track",
        0,
    )

    approaching = summary.get(
        "approaching",
        0,
    )

    breached = summary.get(
        "breached",
        0,
    )

    resolved = summary.get(
        "resolved",
        0,
    )

    unavailable = summary.get(
        "unavailable",
        0,
    )

    active = (
        on_track
        + approaching
        + breached
    )

    attention_required = (
        approaching
        + breached
    )

    # --------------------------------------------------------
    # Safety check
    # --------------------------------------------------------

    if total == 0:

        total = (
            active
            + resolved
            + unavailable
        )

    return {

        "total": total,

        "on_track": on_track,

        "approaching": approaching,

        "breached": breached,

        "resolved": resolved,

        "unavailable": unavailable,

        "active": active,

        "attention_required": (
            attention_required
        ),
    }


# ============================================================
# TEAM SLA SUMMARY
# ============================================================

def get_team_sla_summary():
    """
    Calculate SLA statistics by assigned support team.

    Returns:

        {
            "Network Support": {
                "total": 5,
                "on_track": 3,
                "approaching": 1,
                "breached": 1,
                "unavailable": 0,
            }
        }
    """

    active_tickets = (
        get_active_sla_tickets()
    )

    team_summary = {}

    for item in active_tickets:

        if not item:
            continue

        team = item.get(
            "assigned_team",
            "Unassigned",
        )

        if not team:

            team = "Unassigned"

        sla = item.get(
            "sla",
            {},
        )

        if not sla:

            sla = {}

        status = sla.get(
            "status",
            "SLA Not Available",
        )

        # ----------------------------------------------------
        # Create team entry
        # ----------------------------------------------------

        if team not in team_summary:

            team_summary[team] = {

                "total": 0,

                "on_track": 0,

                "approaching": 0,

                "breached": 0,

                "unavailable": 0,
            }

        # ----------------------------------------------------
        # Increment total
        # ----------------------------------------------------

        team_summary[team]["total"] += 1

        # ----------------------------------------------------
        # Increment SLA status
        # ----------------------------------------------------

        if status == "SLA On Track":

            team_summary[team]["on_track"] += 1

        elif status == "SLA Approaching":

            team_summary[team]["approaching"] += 1

        elif status == "SLA Breached":

            team_summary[team]["breached"] += 1

        else:

            team_summary[team]["unavailable"] += 1

    return team_summary


# ============================================================
# SLA PRIORITY QUEUE
# ============================================================

def get_sla_priority_queue():
    """
    Return tickets ordered by SLA urgency.

    Priority:

        1. SLA Breached
        2. SLA Approaching
        3. SLA On Track
        4. SLA Not Available
    """

    active_tickets = (
        get_active_sla_tickets()
    )

    def priority(item):

        if not item:

            return 4

        sla = item.get(
            "sla",
            {},
        )

        status = sla.get(
            "status",
            "SLA Not Available",
        )

        if status == "SLA Breached":

            return 1

        if status == "SLA Approaching":

            return 2

        if status == "SLA On Track":

            return 3

        return 4

    active_tickets.sort(
        key=priority
    )

    return active_tickets


# ============================================================
# SLA HEALTH
# ============================================================

def get_sla_health():
    """
    Return the overall SLA health of the system.
    """

    statistics = get_sla_statistics()

    active = statistics.get(
        "active",
        0,
    )

    if active == 0:

        return {

            "status": "No Active Tickets",

            "icon": "⚪",

            "message": (
                "There are currently no active "
                "tickets requiring SLA monitoring."
            ),
        }

    breached = statistics.get(
        "breached",
        0,
    )

    approaching = statistics.get(
        "approaching",
        0,
    )

    # --------------------------------------------------------
    # Critical
    # --------------------------------------------------------

    if breached > 0:

        return {

            "status": "Critical",

            "icon": "🔴",

            "message": (
                f"{breached} ticket(s) have breached "
                "their SLA and require immediate attention."
            ),
        }

    # --------------------------------------------------------
    # Warning
    # --------------------------------------------------------

    if approaching > 0:

        return {

            "status": "Warning",

            "icon": "🟡",

            "message": (
                f"{approaching} ticket(s) are approaching "
                "their SLA deadline."
            ),
        }

    # --------------------------------------------------------
    # Healthy
    # --------------------------------------------------------

    return {

        "status": "Healthy",

        "icon": "🟢",

        "message": (
            "All active tickets are currently "
            "within their SLA."
        ),
    }


# ============================================================
# SLA HEALTH SCORE
# ============================================================

def get_sla_health_score():
    """
    Calculate a simple SLA health percentage.

    The score represents the percentage of active tickets
    that are currently on track.

    Returns:

        {
            "score": 75.0,
            "status": "Healthy"
        }
    """

    statistics = get_sla_statistics()

    active = statistics.get(
        "active",
        0,
    )

    on_track = statistics.get(
        "on_track",
        0,
    )

    if active == 0:

        return {
            "score": 100.0,
            "status": "No Active Tickets",
        }

    score = (
        on_track / active
    ) * 100

    if score >= 80:

        status = "Healthy"

    elif score >= 50:

        status = "Warning"

    else:

        status = "Critical"

    return {

        "score": round(
            score,
            1,
        ),

        "status": status,
    }


# ============================================================
# SLA BREACH COUNT BY TEAM
# ============================================================

def get_team_sla_breach_counts():
    """
    Return the number of SLA breaches by team.

    Example:

        {
            "Network Support": 3,
            "Hardware Support": 2
        }
    """

    team_summary = (
        get_team_sla_summary()
    )

    breach_counts = {}

    for team, data in team_summary.items():

        breach_counts[team] = data.get(
            "breached",
            0,
        )

    return breach_counts


# ============================================================
# SLA APPROACHING COUNT BY TEAM
# ============================================================

def get_team_sla_approaching_counts():
    """
    Return the number of approaching SLA tickets by team.
    """

    team_summary = (
        get_team_sla_summary()
    )

    approaching_counts = {}

    for team, data in team_summary.items():

        approaching_counts[team] = data.get(
            "approaching",
            0,
        )

    return approaching_counts


# ============================================================
# SLA REPORT
# ============================================================

def generate_sla_report():
    """
    Generate a complete SLA monitoring report.

    Useful for:

        - Admin dashboards
        - Management reports
        - Future email notifications
        - Scheduled monitoring
        - Analytics
    """

    dashboard = (
        get_sla_dashboard_data()
    )

    statistics = (
        get_sla_statistics()
    )

    team_summary = (
        get_team_sla_summary()
    )

    health = (
        get_sla_health()
    )

    health_score = (
        get_sla_health_score()
    )

    return {

        "generated_at": (
            datetime.now().isoformat()
        ),

        "health": health,

        "health_score": health_score,

        "statistics": statistics,

        "team_summary": team_summary,

        "breached_tickets": (
            dashboard["breached"]
        ),

        "approaching_tickets": (
            dashboard["approaching"]
        ),

        "on_track_tickets": (
            dashboard["on_track"]
        ),

        "resolved_tickets": (
            dashboard["resolved"]
        ),

        "unavailable_tickets": (
            dashboard["unavailable"]
        ),

        "team_breach_counts": (
            get_team_sla_breach_counts()
        ),

        "team_approaching_counts": (
            get_team_sla_approaching_counts()
        ),
    }


# ============================================================
# SLA MONITOR STATUS
# ============================================================

def get_sla_monitor_status():
    """
    Return a compact SLA monitoring status.

    Useful for displaying a high-level status
    in the Admin Dashboard.
    """

    statistics = (
        get_sla_statistics()
    )

    health = (
        get_sla_health()
    )

    return {

        "status": health["status"],

        "icon": health["icon"],

        "message": health["message"],

        "total": statistics["total"],

        "active": statistics["active"],

        "on_track": statistics["on_track"],

        "approaching": statistics["approaching"],

        "breached": statistics["breached"],

        "resolved": statistics["resolved"],

        "attention_required": (
            statistics["attention_required"]
        ),
    }