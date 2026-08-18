from datetime import datetime

from database import (
    get_connection,
)


# ============================================================
# NOTIFICATION DATABASE INITIALIZATION
# ============================================================

def create_notification_table():
    """
    Create the notifications table if it does not exist.

    Notifications are stored permanently in SQLite so they
    survive Streamlit reruns and application restarts.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                recipient_email TEXT NOT NULL,
                notification_type TEXT NOT NULL,
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                ticket_id TEXT,
                created_at TEXT NOT NULL,
                read INTEGER NOT NULL DEFAULT 0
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
# CREATE NOTIFICATION
# ============================================================

def create_notification(
    recipient_email,
    notification_type,
    title,
    message,
    ticket_id=None,
):
    """
    Create and permanently store an in-app notification.
    """

    if not recipient_email:

        raise ValueError(
            "Recipient email cannot be empty."
        )

    if not notification_type:

        raise ValueError(
            "Notification type cannot be empty."
        )

    if not title:

        raise ValueError(
            "Notification title cannot be empty."
        )

    if not message:

        raise ValueError(
            "Notification message cannot be empty."
        )

    recipient_email = (
        recipient_email.strip().lower()
    )

    now = datetime.now().isoformat()

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO notifications (
                recipient_email,
                notification_type,
                title,
                message,
                ticket_id,
                created_at,
                read
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                recipient_email,
                notification_type,
                title,
                message,
                ticket_id,
                now,
                0,
            ),
        )

        notification_id = cursor.lastrowid

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()

    return {
        "id": notification_id,
        "recipient_email": recipient_email,
        "notification_type": notification_type,
        "title": title,
        "message": message,
        "ticket_id": ticket_id,
        "created_at": now,
        "read": False,
    }


# ============================================================
# GET USER NOTIFICATIONS
# ============================================================

def get_user_notifications(
    recipient_email,
):
    """
    Return all notifications belonging to a user.

    Notifications are returned newest first.
    """

    if not recipient_email:

        return []

    recipient_email = (
        recipient_email.strip().lower()
    )

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                id,
                recipient_email,
                notification_type,
                title,
                message,
                ticket_id,
                created_at,
                read
            FROM notifications
            WHERE LOWER(TRIM(recipient_email)) = ?
            ORDER BY id DESC
            """,
            (
                recipient_email,
            ),
        )

        rows = cursor.fetchall()

    finally:

        connection.close()

    return [
        {
            "id": row[0],
            "recipient_email": row[1],
            "notification_type": row[2],
            "title": row[3],
            "message": row[4],
            "ticket_id": row[5],
            "created_at": row[6],
            "read": bool(row[7]),
        }
        for row in rows
    ]


# ============================================================
# GET UNREAD NOTIFICATIONS
# ============================================================

def get_unread_notifications(
    recipient_email,
):
    """
    Return only unread notifications for a user.
    """

    if not recipient_email:

        return []

    recipient_email = (
        recipient_email.strip().lower()
    )

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                id,
                recipient_email,
                notification_type,
                title,
                message,
                ticket_id,
                created_at,
                read
            FROM notifications
            WHERE LOWER(TRIM(recipient_email)) = ?
            AND read = 0
            ORDER BY id DESC
            """,
            (
                recipient_email,
            ),
        )

        rows = cursor.fetchall()

    finally:

        connection.close()

    return [
        {
            "id": row[0],
            "recipient_email": row[1],
            "notification_type": row[2],
            "title": row[3],
            "message": row[4],
            "ticket_id": row[5],
            "created_at": row[6],
            "read": bool(row[7]),
        }
        for row in rows
    ]


# ============================================================
# UNREAD COUNT
# ============================================================

def get_unread_notification_count(
    recipient_email,
):
    """
    Return the number of unread notifications
    belonging to a user.
    """

    if not recipient_email:

        return 0

    recipient_email = (
        recipient_email.strip().lower()
    )

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM notifications
            WHERE LOWER(TRIM(recipient_email)) = ?
            AND read = 0
            """,
            (
                recipient_email,
            ),
        )

        result = cursor.fetchone()

        return result[0] if result else 0

    finally:

        connection.close()


# ============================================================
# GET SINGLE NOTIFICATION
# ============================================================

def get_notification(
    notification_id,
):
    """
    Return a single notification by ID.
    """

    if not notification_id:

        return None

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                id,
                recipient_email,
                notification_type,
                title,
                message,
                ticket_id,
                created_at,
                read
            FROM notifications
            WHERE id = ?
            """,
            (
                notification_id,
            ),
        )

        row = cursor.fetchone()

    finally:

        connection.close()

    if not row:

        return None

    return {
        "id": row[0],
        "recipient_email": row[1],
        "notification_type": row[2],
        "title": row[3],
        "message": row[4],
        "ticket_id": row[5],
        "created_at": row[6],
        "read": bool(row[7]),
    }


# ============================================================
# MARK NOTIFICATION AS READ
# ============================================================

def mark_notification_as_read(
    notification_id,
):
    """
    Mark one notification as read.

    Returns:
        True if a notification was updated.
        False if it could not be found.
    """

    if not notification_id:

        return False

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE notifications
            SET read = 1
            WHERE id = ?
            """,
            (
                notification_id,
            ),
        )

        updated = cursor.rowcount > 0

        connection.commit()

        return updated

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# ============================================================
# MARK ALL NOTIFICATIONS AS READ
# ============================================================

def mark_all_notifications_as_read(
    recipient_email,
):
    """
    Mark all notifications belonging to a user as read.

    Returns:
        Number of notifications marked as read.
    """

    if not recipient_email:

        return 0

    recipient_email = (
        recipient_email.strip().lower()
    )

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE notifications
            SET read = 1
            WHERE LOWER(TRIM(recipient_email)) = ?
            AND read = 0
            """,
            (
                recipient_email,
            ),
        )

        updated_count = cursor.rowcount

        connection.commit()

        return updated_count

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# ============================================================
# DELETE NOTIFICATION
# ============================================================

def delete_notification(
    notification_id,
):
    """
    Delete one notification.

    Returns:
        True if deleted.
        False if notification does not exist.
    """

    if not notification_id:

        return False

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            DELETE FROM notifications
            WHERE id = ?
            """,
            (
                notification_id,
            ),
        )

        deleted = cursor.rowcount > 0

        connection.commit()

        return deleted

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# ============================================================
# DELETE USER NOTIFICATIONS
# ============================================================

def delete_all_user_notifications(
    recipient_email,
):
    """
    Delete all notifications belonging to a user.

    Returns:
        Number of deleted notifications.
    """

    if not recipient_email:

        return 0

    recipient_email = (
        recipient_email.strip().lower()
    )

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            DELETE FROM notifications
            WHERE LOWER(TRIM(recipient_email)) = ?
            """,
            (
                recipient_email,
            ),
        )

        deleted_count = cursor.rowcount

        connection.commit()

        return deleted_count

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# ============================================================
# GET TICKET NOTIFICATIONS
# ============================================================

def get_ticket_notifications(
    ticket_id,
):
    """
    Return all notifications associated with a ticket.

    Notifications are returned newest first.
    """

    if not ticket_id:

        return []

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                id,
                recipient_email,
                notification_type,
                title,
                message,
                ticket_id,
                created_at,
                read
            FROM notifications
            WHERE ticket_id = ?
            ORDER BY id DESC
            """,
            (
                ticket_id,
            ),
        )

        rows = cursor.fetchall()

    finally:

        connection.close()

    return [
        {
            "id": row[0],
            "recipient_email": row[1],
            "notification_type": row[2],
            "title": row[3],
            "message": row[4],
            "ticket_id": row[5],
            "created_at": row[6],
            "read": bool(row[7]),
        }
        for row in rows
    ]


# ============================================================
# NOTIFY TICKET STATUS CHANGE
# ============================================================

def notify_ticket_status_change(
    recipient_email,
    ticket_id,
    old_status,
    new_status,
):
    """
    Create a notification when a ticket status changes.
    """

    return create_notification(
        recipient_email=recipient_email,
        notification_type="Ticket Status",
        title="Ticket Status Updated",
        message=(
            f"Your ticket {ticket_id} status changed "
            f"from '{old_status}' to '{new_status}'."
        ),
        ticket_id=ticket_id,
    )


# ============================================================
# NOTIFY TICKET RESOLVED
# ============================================================

def notify_ticket_resolved(
    recipient_email,
    ticket_id,
):
    """
    Create a notification when a ticket is resolved.
    """

    return create_notification(
        recipient_email=recipient_email,
        notification_type="Ticket Resolved",
        title="Ticket Resolved",
        message=(
            f"Your ticket {ticket_id} has been "
            "marked as resolved."
        ),
        ticket_id=ticket_id,
    )


# ============================================================
# NOTIFY TICKET ASSIGNED
# ============================================================

def notify_ticket_assigned(
    recipient_email,
    ticket_id,
    assigned_team,
):
    """
    Create a notification when a ticket is assigned
    to a support team.
    """

    return create_notification(
        recipient_email=recipient_email,
        notification_type="Ticket Assignment",
        title="Ticket Assigned",
        message=(
            f"Your ticket {ticket_id} has been assigned "
            f"to {assigned_team}."
        ),
        ticket_id=ticket_id,
    )


# ============================================================
# NOTIFY TICKET REASSIGNED
# ============================================================

def notify_ticket_reassigned(
    recipient_email,
    ticket_id,
    previous_team,
    new_team,
):
    """
    Create a notification when a ticket is reassigned.
    """

    return create_notification(
        recipient_email=recipient_email,
        notification_type="Ticket Reassignment",
        title="Ticket Reassigned",
        message=(
            f"Your ticket {ticket_id} was reassigned "
            f"from {previous_team} to {new_team}."
        ),
        ticket_id=ticket_id,
    )


# ============================================================
# NOTIFY SLA APPROACHING
# ============================================================

def notify_sla_approaching(
    recipient_email,
    ticket_id,
    remaining,
):
    """
    Create an SLA approaching notification.
    """

    return create_notification(
        recipient_email=recipient_email,
        notification_type="SLA Approaching",
        title="SLA Deadline Approaching",
        message=(
            f"Ticket {ticket_id} is approaching its "
            f"SLA deadline. Remaining time: {remaining}."
        ),
        ticket_id=ticket_id,
    )


# ============================================================
# NOTIFY SLA BREACHED
# ============================================================

def notify_sla_breached(
    recipient_email,
    ticket_id,
):
    """
    Create an SLA breach notification.
    """

    return create_notification(
        recipient_email=recipient_email,
        notification_type="SLA Breached",
        title="SLA Breached",
        message=(
            f"Ticket {ticket_id} has breached its "
            "SLA deadline and requires immediate attention."
        ),
        ticket_id=ticket_id,
    )


# ============================================================
# NOTIFY GENERIC TICKET UPDATE
# ============================================================

def notify_ticket_update(
    recipient_email,
    ticket_id,
    title,
    message,
    notification_type="Ticket Update",
):
    """
    Create a generic ticket-related notification.
    """

    return create_notification(
        recipient_email=recipient_email,
        notification_type=notification_type,
        title=title,
        message=message,
        ticket_id=ticket_id,
    )