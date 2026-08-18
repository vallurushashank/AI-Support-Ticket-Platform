import sqlite3
from datetime import datetime


# ============================================================
# DATABASE CONFIGURATION
# ============================================================

DATABASE_NAME = "supportiq.db"


# ============================================================
# DATABASE CONNECTION
# ============================================================

def get_connection():
    """
    Create and return a SQLite database connection.
    """
    return sqlite3.connect(DATABASE_NAME)


# ============================================================
# GENERAL TICKET STATISTICS
# ============================================================

def get_ticket_statistics():
    """
    Return overall ticket statistics.
    """

    connection = get_connection()
    cursor = connection.cursor()

    statistics = {}

    # --------------------------------------------------------
    # TOTAL TICKETS
    # --------------------------------------------------------

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM tickets
        """
    )

    statistics["total"] = cursor.fetchone()[0]

    # --------------------------------------------------------
    # OPEN
    # --------------------------------------------------------

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM tickets
        WHERE status = 'Open'
        """
    )

    statistics["open"] = cursor.fetchone()[0]

    # --------------------------------------------------------
    # IN PROGRESS
    # --------------------------------------------------------

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM tickets
        WHERE status = 'In Progress'
        """
    )

    statistics["in_progress"] = cursor.fetchone()[0]

    # --------------------------------------------------------
    # RESOLVED
    # --------------------------------------------------------

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM tickets
        WHERE status = 'Resolved'
        """
    )

    statistics["resolved"] = cursor.fetchone()[0]

    # --------------------------------------------------------
    # HIGH PRIORITY
    # --------------------------------------------------------

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM tickets
        WHERE priority = 'High'
        """
    )

    statistics["high"] = cursor.fetchone()[0]

    # --------------------------------------------------------
    # MEDIUM PRIORITY
    # --------------------------------------------------------

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM tickets
        WHERE priority = 'Medium'
        """
    )

    statistics["medium"] = cursor.fetchone()[0]

    # --------------------------------------------------------
    # LOW PRIORITY
    # --------------------------------------------------------

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM tickets
        WHERE priority = 'Low'
        """
    )

    statistics["low"] = cursor.fetchone()[0]

    connection.close()

    return statistics


# ============================================================
# STATUS DISTRIBUTION
# ============================================================

def get_status_distribution():
    """
    Return ticket counts grouped by status.
    """

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            status,
            COUNT(*) AS ticket_count
        FROM tickets
        GROUP BY status
        ORDER BY ticket_count DESC
        """
    )

    results = cursor.fetchall()

    connection.close()

    return results


# ============================================================
# PRIORITY DISTRIBUTION
# ============================================================

def get_priority_distribution():
    """
    Return ticket counts grouped by priority.
    """

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            priority,
            COUNT(*) AS ticket_count
        FROM tickets
        GROUP BY priority
        ORDER BY ticket_count DESC
        """
    )

    results = cursor.fetchall()

    connection.close()

    return results


# ============================================================
# CATEGORY DISTRIBUTION
# ============================================================

def get_category_distribution():
    """
    Return ticket counts grouped by category.
    """

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            category,
            COUNT(*) AS ticket_count
        FROM tickets
        GROUP BY category
        ORDER BY ticket_count DESC
        """
    )

    results = cursor.fetchall()

    connection.close()

    return results


# ============================================================
# TEAM WORKLOAD
# ============================================================

def get_team_workload():
    """
    Return the number of tickets assigned to each
    support team.
    """

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            assigned_team,
            COUNT(*) AS ticket_count
        FROM ticket_assignments
        GROUP BY assigned_team
        ORDER BY ticket_count DESC
        """
    )

    results = cursor.fetchall()

    connection.close()

    return results


# ============================================================
# TEAM PERFORMANCE
# ============================================================

def get_team_performance():
    """
    Return ticket workload and resolution statistics
    for every support team.
    """

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            ta.assigned_team,

            COUNT(t.id) AS total_tickets,

            SUM(
                CASE
                    WHEN t.status = 'Open'
                    THEN 1
                    ELSE 0
                END
            ) AS open_tickets,

            SUM(
                CASE
                    WHEN t.status = 'In Progress'
                    THEN 1
                    ELSE 0
                END
            ) AS in_progress_tickets,

            SUM(
                CASE
                    WHEN t.status = 'Resolved'
                    THEN 1
                    ELSE 0
                END
            ) AS resolved_tickets

        FROM ticket_assignments ta

        LEFT JOIN tickets t
            ON ta.ticket_id = t.ticket_id

        GROUP BY ta.assigned_team

        ORDER BY total_tickets DESC
        """
    )

    results = cursor.fetchall()

    connection.close()

    return results


# ============================================================
# SLA STATISTICS
# ============================================================

def get_sla_statistics():
    """
    Analyze ticket SLA performance.

    SLA categories:

        On Track
        Approaching
        Breached
    """

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            ticket_id,
            resolution_due
        FROM ticket_sla
        """
    )

    sla_records = cursor.fetchall()

    connection.close()

    on_track = 0
    approaching = 0
    breached = 0

    now = datetime.now()

    for ticket_id, resolution_due in sla_records:

        if not resolution_due:
            continue

        try:

            due_time = datetime.fromisoformat(
                str(resolution_due)
            )

        except Exception:

            continue

        remaining_seconds = (
            due_time - now
        ).total_seconds()

        # ----------------------------------------------------
        # BREACHED
        # ----------------------------------------------------

        if remaining_seconds <= 0:

            breached += 1

        # ----------------------------------------------------
        # APPROACHING
        #
        # Less than 25% of a day remaining
        # ----------------------------------------------------

        elif remaining_seconds <= 6 * 60 * 60:

            approaching += 1

        # ----------------------------------------------------
        # ON TRACK
        # ----------------------------------------------------

        else:

            on_track += 1

    total = (
        on_track
        + approaching
        + breached
    )

    breach_percentage = 0

    if total > 0:

        breach_percentage = (
            breached / total
        ) * 100

    return {
        "total": total,
        "on_track": on_track,
        "approaching": approaching,
        "breached": breached,
        "breach_percentage": round(
            breach_percentage,
            2,
        ),
    }


# ============================================================
# HIGH PRIORITY OPEN TICKETS
# ============================================================

def get_high_priority_open_tickets():
    """
    Return unresolved high-priority tickets.
    """

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            id,
            ticket_id,
            name,
            subject,
            category,
            priority,
            status
        FROM tickets

        WHERE priority = 'High'

        AND status != 'Resolved'

        ORDER BY id DESC
        """
    )

    results = cursor.fetchall()

    connection.close()

    return results


# ============================================================
# RECENT TICKETS
# ============================================================

def get_recent_tickets(limit=10):
    """
    Return the most recently created tickets.
    """

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            id,
            ticket_id,
            name,
            subject,
            category,
            priority,
            status
        FROM tickets
        ORDER BY id DESC
        LIMIT ?
        """,
        (
            limit,
        ),
    )

    results = cursor.fetchall()

    connection.close()

    return results


# ============================================================
# RESOLUTION RATE
# ============================================================

def get_resolution_rate():
    """
    Calculate the percentage of tickets that are resolved.
    """

    statistics = get_ticket_statistics()

    total = statistics["total"]
    resolved = statistics["resolved"]

    if total == 0:

        return 0

    return round(
        (resolved / total) * 100,
        2,
    )


# ============================================================
# OPEN TICKET RATE
# ============================================================

def get_open_ticket_rate():
    """
    Calculate the percentage of tickets that are
    currently unresolved.
    """

    statistics = get_ticket_statistics()

    total = statistics["total"]

    unresolved = (
        statistics["open"]
        + statistics["in_progress"]
    )

    if total == 0:

        return 0

    return round(
        (unresolved / total) * 100,
        2,
    )


# ============================================================
# CATEGORY PERFORMANCE
# ============================================================

def get_category_performance():
    """
    Return ticket counts and resolution counts
    grouped by category.
    """

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            category,

            COUNT(*) AS total_tickets,

            SUM(
                CASE
                    WHEN status = 'Resolved'
                    THEN 1
                    ELSE 0
                END
            ) AS resolved_tickets,

            SUM(
                CASE
                    WHEN status != 'Resolved'
                    THEN 1
                    ELSE 0
                END
            ) AS unresolved_tickets

        FROM tickets

        GROUP BY category

        ORDER BY total_tickets DESC
        """
    )

    results = cursor.fetchall()

    connection.close()

    return results


# ============================================================
# ACTIVITY STATISTICS
# ============================================================

def get_activity_statistics():
    """
    Return counts of important ticket lifecycle activities.
    """

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            action,
            COUNT(*) AS action_count
        FROM ticket_history
        GROUP BY action
        ORDER BY action_count DESC
        """
    )

    results = cursor.fetchall()

    connection.close()

    return results


# ============================================================
# DASHBOARD SUMMARY
# ============================================================

def get_dashboard_summary():
    """
    Return a combined summary for the Admin Dashboard.

    This function gives the dashboard a single function
    to call instead of repeatedly querying the database.
    """

    statistics = get_ticket_statistics()

    sla_statistics = get_sla_statistics()

    resolution_rate = get_resolution_rate()

    open_rate = get_open_ticket_rate()

    return {
        "tickets": statistics,
        "sla": sla_statistics,
        "resolution_rate": resolution_rate,
        "open_rate": open_rate,
    }