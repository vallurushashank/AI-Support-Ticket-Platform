import sqlite3
from datetime import datetime, timedelta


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

    connection = sqlite3.connect(
        DATABASE_NAME,
        timeout=10,
    )

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    return connection


# ============================================================
# DATABASE INITIALIZATION
# ============================================================

def initialize_database():
    """
    Create all SupportIQ database tables.

    Safe to call multiple times.
    """

    create_table()
    create_knowledge_table()
    create_assignment_table()
    create_sla_table()
    create_ticket_history_table()

    # --------------------------------------------------------
    # IMPORTANT
    # --------------------------------------------------------
    # notification.py currently uses in-memory storage:
    #
    #     _notifications = []
    #
    # Therefore we DO NOT import or initialize a notification
    # database table here.
    #
    # This avoids a circular import and prevents:
    #
    # ImportError:
    # cannot import name 'create_notification_table'
    #
    # If notifications are later moved to SQLite, the
    # notification table can be added properly.
    # --------------------------------------------------------


# ============================================================
# TICKETS TABLE
# ============================================================

def create_table():
    """
    Create the tickets table if it does not exist.

    Also performs migration for older databases.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                subject TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT,
                priority TEXT,
                status TEXT NOT NULL DEFAULT 'Open',
                resolution_notes TEXT DEFAULT ''
            )
            """
        )

        # ----------------------------------------------------
        # DATABASE MIGRATION
        # ----------------------------------------------------

        cursor.execute(
            "PRAGMA table_info(tickets)"
        )

        columns = [
            column[1]
            for column in cursor.fetchall()
        ]

        if "resolution_notes" not in columns:

            cursor.execute(
                """
                ALTER TABLE tickets
                ADD COLUMN resolution_notes TEXT DEFAULT ''
                """
            )

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# ============================================================
# SAVE TICKET
# ============================================================

def save_ticket(ticket):
    """
    Save a new support ticket.

    Automatically:
        1. Creates ticket
        2. Records ticket history
        3. Assigns support team
        4. Creates SLA

    Returns:
        Ticket public ID.
    """

    required_fields = [
        "ticket_id",
        "name",
        "email",
        "subject",
        "description",
        "category",
        "priority",
        "status",
    ]

    for field in required_fields:

        if field not in ticket:

            raise ValueError(
                f"Missing required ticket field: {field}"
            )

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO tickets (
                ticket_id,
                name,
                email,
                subject,
                description,
                category,
                priority,
                status,
                resolution_notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ticket["ticket_id"],
                ticket["name"],
                ticket["email"],
                ticket["subject"],
                ticket["description"],
                ticket["category"],
                ticket["priority"],
                ticket["status"],
                ticket.get(
                    "resolution_notes",
                    "",
                ),
            ),
        )

        connection.commit()

    except sqlite3.IntegrityError as error:

        connection.rollback()

        raise ValueError(
            f"Could not create ticket: {error}"
        )

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()

    ticket_id = ticket["ticket_id"]

    # --------------------------------------------------------
    # TICKET HISTORY
    # --------------------------------------------------------

    try:

        save_ticket_history(
            ticket_id,
            "Ticket Created",
            (
                f"Ticket created with "
                f"{ticket['priority']} priority "
                f"and {ticket['category']} category."
            ),
        )

    except Exception as error:

        print(
            f"Ticket history creation failed: {error}"
        )

    # --------------------------------------------------------
    # AUTOMATIC TEAM ASSIGNMENT
    # --------------------------------------------------------

    try:

        auto_assign_ticket(
            ticket_id,
            ticket["category"],
        )

    except Exception as error:

        print(
            f"Automatic ticket assignment failed: {error}"
        )

    # --------------------------------------------------------
    # AUTOMATIC SLA CREATION
    # --------------------------------------------------------

    try:

        create_ticket_sla(
            ticket_id,
            ticket["priority"],
        )

    except Exception as error:

        print(
            f"Automatic SLA creation failed: {error}"
        )

    return ticket_id


# ============================================================
# GET TICKETS
# ============================================================

def get_tickets():
    """
    Return all tickets ordered from newest to oldest.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                id,
                ticket_id,
                name,
                email,
                subject,
                description,
                category,
                priority,
                status,
                resolution_notes
            FROM tickets
            ORDER BY id DESC
            """
        )

        return cursor.fetchall()

    finally:

        connection.close()


# ============================================================
# GET SINGLE TICKET
# ============================================================

def get_ticket(database_id):
    """
    Return one ticket using its database ID.
    """

    if database_id is None:
        return None

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                id,
                ticket_id,
                name,
                email,
                subject,
                description,
                category,
                priority,
                status,
                resolution_notes
            FROM tickets
            WHERE id = ?
            """,
            (
                database_id,
            ),
        )

        return cursor.fetchone()

    finally:

        connection.close()


# ============================================================
# UPDATE TICKET
# ============================================================

def update_ticket(
    database_id,
    new_status,
    resolution_notes="",
):
    """
    Update ticket status and resolution notes.

    Records changes in ticket history.
    """

    valid_statuses = [
        "Open",
        "In Progress",
        "Resolved",
    ]

    if new_status not in valid_statuses:

        raise ValueError(
            f"Invalid ticket status: {new_status}"
        )

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                ticket_id,
                status,
                resolution_notes
            FROM tickets
            WHERE id = ?
            """,
            (
                database_id,
            ),
        )

        existing_ticket = cursor.fetchone()

        if not existing_ticket:

            raise ValueError(
                "Ticket could not be found."
            )

        ticket_id = existing_ticket[0]
        old_status = existing_ticket[1]
        old_resolution_notes = (
            existing_ticket[2] or ""
        )

        resolution_notes = (
            resolution_notes or ""
        )

        cursor.execute(
            """
            UPDATE tickets
            SET
                status = ?,
                resolution_notes = ?
            WHERE id = ?
            """,
            (
                new_status,
                resolution_notes,
                database_id,
            ),
        )

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()

    # --------------------------------------------------------
    # STATUS HISTORY
    # --------------------------------------------------------

    if old_status != new_status:

        try:

            save_ticket_history(
                ticket_id,
                "Status Changed",
                (
                    f"Status changed from "
                    f"'{old_status}' to "
                    f"'{new_status}'."
                ),
            )

        except Exception as error:

            print(
                f"Status history creation failed: {error}"
            )

    # --------------------------------------------------------
    # RESOLUTION NOTES HISTORY
    # --------------------------------------------------------

    if (
        resolution_notes
        and resolution_notes != old_resolution_notes
    ):

        try:

            save_ticket_history(
                ticket_id,
                "Resolution Notes Updated",
                resolution_notes,
            )

        except Exception as error:

            print(
                f"Resolution history creation failed: "
                f"{error}"
            )

    # --------------------------------------------------------
    # RESOLUTION EVENT
    # --------------------------------------------------------

    if (
        old_status != "Resolved"
        and new_status == "Resolved"
    ):

        try:

            save_ticket_history(
                ticket_id,
                "Ticket Resolved",
                "Ticket was marked as resolved.",
            )

        except Exception as error:

            print(
                f"Resolution event creation failed: "
                f"{error}"
            )


# ============================================================
# KNOWLEDGE BASE TABLE
# ============================================================

def create_knowledge_table():
    """
    Create the knowledge articles table.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS knowledge_articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                keywords TEXT NOT NULL,
                solution TEXT NOT NULL
            )
            """
        )

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# ============================================================
# SAVE KNOWLEDGE ARTICLE
# ============================================================

def save_knowledge_article(
    title,
    keywords,
    solution,
):
    """
    Save a new knowledge-base article.
    """

    if not title or not title.strip():
        raise ValueError("Knowledge article title is required.")

    if not keywords or not keywords.strip():
        raise ValueError("Knowledge article keywords are required.")

    if not solution or not solution.strip():
        raise ValueError("Knowledge article solution is required.")

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO knowledge_articles (
                title,
                keywords,
                solution
            )
            VALUES (?, ?, ?)
            """,
            (
                title.strip(),
                keywords.strip(),
                solution.strip(),
            ),
        )

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# ============================================================
# GET KNOWLEDGE ARTICLES
# ============================================================

def get_knowledge_articles():
    """
    Return all knowledge-base articles.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                id,
                title,
                keywords,
                solution
            FROM knowledge_articles
            ORDER BY id DESC
            """
        )

        return cursor.fetchall()

    finally:

        connection.close()


# ============================================================
# TICKET ASSIGNMENT TABLE
# ============================================================

def create_assignment_table():
    """
    Create the ticket assignment table.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS ticket_assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id TEXT UNIQUE NOT NULL,
                assigned_team TEXT NOT NULL,
                assigned_at TIMESTAMP
                    DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# ============================================================
# SAVE TICKET ASSIGNMENT
# ============================================================

def save_ticket_assignment(
    ticket_id,
    assigned_team,
):
    """
    Create or replace a ticket assignment.

    Records assignment changes in history.
    """

    if not ticket_id:

        raise ValueError(
            "Ticket ID cannot be empty."
        )

    if not assigned_team:

        raise ValueError(
            "Assigned team cannot be empty."
        )

    connection = get_connection()

    try:

        cursor = connection.cursor()

        # ----------------------------------------------------
        # VERIFY TICKET EXISTS
        # ----------------------------------------------------

        cursor.execute(
            """
            SELECT ticket_id
            FROM tickets
            WHERE ticket_id = ?
            """,
            (
                ticket_id,
            ),
        )

        ticket_exists = cursor.fetchone()

        if not ticket_exists:

            raise ValueError(
                f"Ticket '{ticket_id}' does not exist."
            )

        # ----------------------------------------------------
        # PREVIOUS TEAM
        # ----------------------------------------------------

        cursor.execute(
            """
            SELECT assigned_team
            FROM ticket_assignments
            WHERE ticket_id = ?
            """,
            (
                ticket_id,
            ),
        )

        existing_assignment = cursor.fetchone()

        previous_team = (
            existing_assignment[0]
            if existing_assignment
            else None
        )

        # ----------------------------------------------------
        # UPSERT ASSIGNMENT
        # ----------------------------------------------------

        if previous_team is None:

            cursor.execute(
                """
                INSERT INTO ticket_assignments (
                    ticket_id,
                    assigned_team
                )
                VALUES (?, ?)
                """,
                (
                    ticket_id,
                    assigned_team,
                ),
            )

        else:

            cursor.execute(
                """
                UPDATE ticket_assignments
                SET
                    assigned_team = ?,
                    assigned_at = CURRENT_TIMESTAMP
                WHERE ticket_id = ?
                """,
                (
                    assigned_team,
                    ticket_id,
                ),
            )

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()

    # --------------------------------------------------------
    # HISTORY
    # --------------------------------------------------------

    try:

        if previous_team is None:

            save_ticket_history(
                ticket_id,
                "Ticket Assigned",
                (
                    f"Ticket assigned to "
                    f"{assigned_team}."
                ),
            )

        elif previous_team != assigned_team:

            save_ticket_history(
                ticket_id,
                "Ticket Reassigned",
                (
                    f"Ticket reassigned from "
                    f"{previous_team} to "
                    f"{assigned_team}."
                ),
            )

    except Exception as error:

        print(
            f"Assignment history creation failed: "
            f"{error}"
        )


# ============================================================
# AUTO ASSIGN TICKET
# ============================================================

def auto_assign_ticket(
    ticket_id,
    category,
):
    """
    Automatically assign a ticket based on category.
    """

    from assignment_engine import (
        get_team_for_category
    )

    assigned_team = get_team_for_category(
        category
    )

    if not assigned_team:

        raise ValueError(
            "Assignment engine returned no team."
        )

    save_ticket_assignment(
        ticket_id,
        assigned_team,
    )

    return assigned_team


# ============================================================
# GET TICKET ASSIGNMENT
# ============================================================

def get_ticket_assignment(ticket_id):
    """
    Return the assigned team.

    Returns 'Unassigned' when no assignment exists.
    """

    if not ticket_id:

        return "Unassigned"

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT assigned_team
            FROM ticket_assignments
            WHERE ticket_id = ?
            """,
            (
                ticket_id,
            ),
        )

        result = cursor.fetchone()

        if result:

            return result[0]

        return "Unassigned"

    finally:

        connection.close()


# ============================================================
# GET ALL ASSIGNMENTS
# ============================================================

def get_all_ticket_assignments():
    """
    Return all ticket assignments.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                ticket_id,
                assigned_team,
                assigned_at
            FROM ticket_assignments
            ORDER BY id DESC
            """
        )

        return cursor.fetchall()

    finally:

        connection.close()


# ============================================================
# SLA TABLE
# ============================================================

def create_sla_table():
    """
    Create the ticket SLA table.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS ticket_sla (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id TEXT UNIQUE NOT NULL,
                response_due TEXT,
                resolution_due TEXT,
                created_at TEXT
            )
            """
        )

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# ============================================================
# CREATE TICKET SLA
# ============================================================

def create_ticket_sla(
    ticket_id,
    priority,
):
    """
    Create SLA deadlines based on priority.

    High:
        Response = 1 hour
        Resolution = 4 hours

    Medium:
        Response = 4 hours
        Resolution = 8 hours

    Low:
        Response = 8 hours
        Resolution = 24 hours
    """

    if not ticket_id:

        raise ValueError(
            "Ticket ID cannot be empty."
        )

    if priority not in [
        "High",
        "Medium",
        "Low",
    ]:

        raise ValueError(
            f"Invalid priority: {priority}"
        )

    now = datetime.now()

    if priority == "High":

        response_due = (
            now + timedelta(hours=1)
        )

        resolution_due = (
            now + timedelta(hours=4)
        )

    elif priority == "Medium":

        response_due = (
            now + timedelta(hours=4)
        )

        resolution_due = (
            now + timedelta(hours=8)
        )

    else:

        response_due = (
            now + timedelta(hours=8)
        )

        resolution_due = (
            now + timedelta(hours=24)
        )

    # --------------------------------------------------------
    # SAVE SLA
    # --------------------------------------------------------

    save_ticket_sla(
        ticket_id,
        response_due.isoformat(),
        resolution_due.isoformat(),
        now.isoformat(),
    )

    # --------------------------------------------------------
    # HISTORY
    # --------------------------------------------------------

    try:

        save_ticket_history(
            ticket_id,
            "SLA Created",
            (
                f"SLA created for {priority} priority. "
                f"Response due: "
                f"{response_due.strftime('%d %b %Y, %I:%M %p')}. "
                f"Resolution due: "
                f"{resolution_due.strftime('%d %b %Y, %I:%M %p')}."
            ),
        )

    except Exception as error:

        print(
            f"SLA history creation failed: {error}"
        )

    return {
        "ticket_id": ticket_id,
        "response_due": response_due.isoformat(),
        "resolution_due": resolution_due.isoformat(),
        "created_at": now.isoformat(),
    }


# ============================================================
# SAVE TICKET SLA
# ============================================================

def save_ticket_sla(
    ticket_id,
    response_due,
    resolution_due,
    created_at,
):
    """
    Save or replace SLA information.
    """

    if not ticket_id:
        raise ValueError("Ticket ID cannot be empty.")

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO ticket_sla (
                ticket_id,
                response_due,
                resolution_due,
                created_at
            )
            VALUES (?, ?, ?, ?)

            ON CONFLICT(ticket_id)
            DO UPDATE SET
                response_due = excluded.response_due,
                resolution_due = excluded.resolution_due,
                created_at = excluded.created_at
            """,
            (
                ticket_id,
                response_due,
                resolution_due,
                created_at,
            ),
        )

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# ============================================================
# GET TICKET SLA
# ============================================================

def get_ticket_sla(ticket_id):
    """
    Return SLA information.

    Returns:

        (
            ticket_id,
            response_due,
            resolution_due,
            created_at
        )

    or None.
    """

    if not ticket_id:

        return None

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                ticket_id,
                response_due,
                resolution_due,
                created_at
            FROM ticket_sla
            WHERE ticket_id = ?
            """,
            (
                ticket_id,
            ),
        )

        return cursor.fetchone()

    finally:

        connection.close()


# ============================================================
# TICKET HISTORY TABLE
# ============================================================

def create_ticket_history_table():
    """
    Create the ticket activity/history table.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS ticket_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id TEXT NOT NULL,
                action TEXT NOT NULL,
                details TEXT,
                created_at TIMESTAMP
                    DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# ============================================================
# SAVE TICKET HISTORY
# ============================================================

def save_ticket_history(
    ticket_id,
    action,
    details="",
):
    """
    Save an activity entry for a ticket.
    """

    if not ticket_id:

        raise ValueError(
            "Ticket ID cannot be empty."
        )

    if not action:

        raise ValueError(
            "History action cannot be empty."
        )

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO ticket_history (
                ticket_id,
                action,
                details
            )
            VALUES (?, ?, ?)
            """,
            (
                ticket_id,
                action,
                details or "",
            ),
        )

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# ============================================================
# GET TICKET HISTORY
# ============================================================

def get_ticket_history(ticket_id):
    """
    Return ticket activity history.

    Newest activities are returned first.
    """

    if not ticket_id:

        return []

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                action,
                details,
                created_at
            FROM ticket_history
            WHERE ticket_id = ?
            ORDER BY id DESC
            """,
            (
                ticket_id,
            ),
        )

        return cursor.fetchall()

    finally:

        connection.close()


# ============================================================
# CUSTOMER DASHBOARD FUNCTIONS
# ============================================================

def get_customer_tickets(email):
    """
    Return all tickets belonging to a customer email.

    Matching is case-insensitive and ignores accidental
    whitespace around the email address.
    """

    if not email:

        return []

    normalized_email = email.strip().lower()

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                id,
                ticket_id,
                name,
                email,
                subject,
                description,
                category,
                priority,
                status,
                resolution_notes
            FROM tickets
            WHERE LOWER(TRIM(email)) = ?
            ORDER BY id DESC
            """,
            (
                normalized_email,
            ),
        )

        return cursor.fetchall()

    finally:

        connection.close()


# ============================================================
# GET CUSTOMER TICKET
# ============================================================

def get_customer_ticket(
    ticket_id,
    email,
):
    """
    Return a specific ticket only if it belongs to
    the supplied customer email.
    """

    if not ticket_id or not email:

        return None

    normalized_email = email.strip().lower()

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                id,
                ticket_id,
                name,
                email,
                subject,
                description,
                category,
                priority,
                status,
                resolution_notes
            FROM tickets
            WHERE ticket_id = ?
            AND LOWER(TRIM(email)) = ?
            """,
            (
                ticket_id,
                normalized_email,
            ),
        )

        return cursor.fetchone()

    finally:

        connection.close()


# ============================================================
# CUSTOMER TICKET SUMMARY
# ============================================================

def get_customer_ticket_summary(email):
    """
    Return ticket statistics for a customer.
    """

    tickets = get_customer_tickets(
        email
    )

    summary = {
        "total": 0,
        "open": 0,
        "in_progress": 0,
        "resolved": 0,
        "high_priority": 0,
    }

    for ticket in tickets:

        status = ticket[8]
        priority = ticket[7]

        summary["total"] += 1

        if status == "Open":

            summary["open"] += 1

        elif status == "In Progress":

            summary["in_progress"] += 1

        elif status == "Resolved":

            summary["resolved"] += 1

        if priority == "High":

            summary["high_priority"] += 1

    return summary


# ============================================================
# GET CUSTOMER TICKET HISTORY
# ============================================================

def get_customer_ticket_history(
    ticket_id,
    email,
):
    """
    Return ticket history only when the ticket belongs
    to the supplied customer email.
    """

    ticket = get_customer_ticket(
        ticket_id,
        email,
    )

    if not ticket:

        return []

    return get_ticket_history(
        ticket_id
    )


# ============================================================
# GET CUSTOMER TICKET SLA
# ============================================================

def get_customer_ticket_sla(
    ticket_id,
    email,
):
    """
    Return SLA information only when the ticket belongs
    to the supplied customer email.
    """

    ticket = get_customer_ticket(
        ticket_id,
        email,
    )

    if not ticket:

        return None

    return get_ticket_sla(
        ticket_id
    )


# ============================================================
# GET CUSTOMER TICKET WITH ASSIGNMENT
# ============================================================

def get_customer_ticket_details(
    ticket_id,
    email,
):
    """
    Return complete customer-safe ticket information.

    Includes:
        - Ticket information
        - Assigned support team
        - SLA information
        - Ticket history
    """

    ticket = get_customer_ticket(
        ticket_id,
        email,
    )

    if not ticket:

        return None

    assigned_team = get_ticket_assignment(
        ticket_id
    )

    sla = get_ticket_sla(
        ticket_id
    )

    history = get_ticket_history(
        ticket_id
    )

    return {
        "ticket": ticket,
        "assigned_team": assigned_team,
        "sla": sla,
        "history": history,
    }


# ============================================================
# DELETE TICKET
# ============================================================

def delete_ticket(database_id):
    """
    Delete a ticket and its related records.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT ticket_id
            FROM tickets
            WHERE id = ?
            """,
            (
                database_id,
            ),
        )

        result = cursor.fetchone()

        if not result:

            raise ValueError(
                "Ticket could not be found."
            )

        ticket_id = result[0]

        # ----------------------------------------------------
        # DELETE HISTORY
        # ----------------------------------------------------

        cursor.execute(
            """
            DELETE FROM ticket_history
            WHERE ticket_id = ?
            """,
            (
                ticket_id,
            ),
        )

        # ----------------------------------------------------
        # DELETE ASSIGNMENT
        # ----------------------------------------------------

        cursor.execute(
            """
            DELETE FROM ticket_assignments
            WHERE ticket_id = ?
            """,
            (
                ticket_id,
            ),
        )

        # ----------------------------------------------------
        # DELETE SLA
        # ----------------------------------------------------

        cursor.execute(
            """
            DELETE FROM ticket_sla
            WHERE ticket_id = ?
            """,
            (
                ticket_id,
            ),
        )

        # ----------------------------------------------------
        # DELETE TICKET
        # ----------------------------------------------------

        cursor.execute(
            """
            DELETE FROM tickets
            WHERE id = ?
            """,
            (
                database_id,
            ),
        )

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# ============================================================
# DATABASE HEALTH CHECK
# ============================================================

def database_health_check():
    """
    Check whether the SupportIQ database is accessible.
    """

    connection = None

    try:

        connection = get_connection()

        connection.execute(
            "SELECT 1"
        )

        return True

    except Exception:

        return False

    finally:

        if connection:

            connection.close()


# ============================================================
# CREATE SLA FOR EXISTING TICKETS
# ============================================================

def create_missing_slas():
    """
    Create SLA records for existing tickets that
    do not currently have an SLA.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                ticket_id,
                priority
            FROM tickets
            WHERE NOT EXISTS (
                SELECT 1
                FROM ticket_sla
                WHERE ticket_sla.ticket_id = tickets.ticket_id
            )
            """
        )

        tickets_without_sla = cursor.fetchall()

    finally:

        connection.close()

    created = 0

    for ticket_id, priority in tickets_without_sla:

        try:

            create_ticket_sla(
                ticket_id,
                priority,
            )

            created += 1

        except Exception as error:

            print(
                f"Could not create SLA for "
                f"{ticket_id}: {error}"
            )

    return created