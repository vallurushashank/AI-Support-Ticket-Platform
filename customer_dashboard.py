import streamlit as st
from datetime import datetime

from database import (
    get_customer_tickets,
    get_customer_ticket_summary,
    get_customer_ticket_details,
)

from auth import (
    get_current_user,
    get_current_user_email,
    logout_user,
)

from notifications import (
    get_user_notifications,
    get_unread_notification_count,
    mark_notification_as_read,
    mark_all_notifications_as_read,
)


# ============================================================
# VISUAL HELPERS
# ============================================================

def priority_icon(priority):
    if priority == "High":
        return "🔴"

    if priority == "Medium":
        return "🟡"

    return "🟢"


def status_icon(status):
    if status == "Open":
        return "🔵"

    if status == "In Progress":
        return "🟡"

    if status == "Resolved":
        return "🟢"

    return "⚪"


def format_due_time(value):

    if not value:
        return "Not available"

    try:

        if isinstance(value, datetime):
            parsed = value

        else:
            parsed = datetime.fromisoformat(
                str(value)
            )

        return parsed.strftime(
            "%d %b %Y, %I:%M %p"
        )

    except Exception:

        return str(value)


# ============================================================
# CUSTOMER DASHBOARD
# ============================================================

def show_customer_dashboard():

    # ========================================================
    # CURRENT USER
    # ========================================================

    user = get_current_user()

    if not user:

        st.error(
            "You must be logged in to access "
            "the Customer Portal."
        )

        return

    customer_email = get_current_user_email()

    customer_name = user.get(
        "name",
        "Customer",
    )

        # ========================================================
    # NOTIFICATION CENTER
    # ========================================================

    try:

        notifications = get_user_notifications(
            customer_email
        )

        unread_count = get_unread_notification_count(
            customer_email
        )

    except Exception as error:

        notifications = []
        unread_count = 0

        st.warning(
            f"⚠️ Could not load notifications: {error}"
        )

    # ========================================================
    # NOTIFICATION HEADER
    # ========================================================

    notification_col1, notification_col2 = st.columns(
        [4, 1]
    )

    with notification_col1:

        st.subheader(
            "🔔 Notifications"
        )

    with notification_col2:

        if unread_count > 0:

            st.metric(
                "Unread",
                unread_count,
            )

        else:

            st.caption(
                "No unread notifications"
            )

    # ========================================================
    # NOTIFICATIONS
    # ========================================================

    if notifications:

        # Newest notifications first
        notifications = sorted(
            notifications,
            key=lambda notification: notification["created_at"],
            reverse=True,
        )

        for notification in notifications:

            notification_id = notification["id"]

            title = notification["title"]

            message = notification["message"]

            created_at = notification["created_at"]

            ticket_id = notification["ticket_id"]

            is_read = notification["read"]

            # ------------------------------------------------
            # Notification container
            # ------------------------------------------------

            with st.container(
                border=True
            ):

                notification_col1, notification_col2 = (
                    st.columns([4, 1])
                )

                with notification_col1:

                    if not is_read:

                        st.markdown(
                            f"### 🔵 {title}"
                        )

                    else:

                        st.markdown(
                            f"### 🔔 {title}"
                        )

                    st.write(
                        message
                    )

                    if ticket_id:

                        st.caption(
                            f"🎫 Ticket #{ticket_id}"
                        )

                    try:

                        formatted_time = (
                            created_at.strftime(
                                "%d %b %Y, %I:%M %p"
                            )
                        )

                    except Exception:

                        formatted_time = str(
                            created_at
                        )

                    st.caption(
                        f"🕒 {formatted_time}"
                    )

                with notification_col2:

                    if not is_read:

                        if st.button(
                            "✓ Mark Read",
                            key=f"mark_read_{notification_id}",
                            use_container_width=True,
                        ):

                            mark_notification_as_read(
                                notification_id
                            )

                            st.rerun()

                    else:

                        st.caption(
                            "✓ Read"
                        )

        # ----------------------------------------------------
        # Mark all as read
        # ----------------------------------------------------

        if unread_count > 0:

            if st.button(
                "✓ Mark All Notifications as Read",
                use_container_width=True,
            ):

                mark_all_notifications_as_read(
                    customer_email
                )

                st.rerun()

    else:

        st.info(
            "🔔 You don't have any notifications yet."
        )

    st.divider()

    # ========================================================
    # HEADER
    # ========================================================

    header_col1, header_col2 = st.columns(
        [4, 1]
    )

    with header_col1:

        st.title(
            "👋 Customer Portal"
        )

        st.write(
            f"Welcome back, **{customer_name}**."
        )

        st.caption(
            customer_email
        )

    with header_col2:

        if st.button(
            "🚪 Logout",
            use_container_width=True,
        ):

            logout_user()

            st.rerun()

    st.divider()

    # ========================================================
    # CUSTOMER SUMMARY
    # ========================================================

    try:

        summary = get_customer_ticket_summary(
            customer_email
        )

    except Exception as error:

        st.error(
            f"❌ Could not load ticket summary: "
            f"{error}"
        )

        return

    summary_col1, summary_col2, summary_col3, summary_col4, summary_col5 = (
        st.columns(5)
    )

    with summary_col1:

        st.metric(
            "🎫 Total Tickets",
            summary["total"],
        )

    with summary_col2:

        st.metric(
            "🔵 Open",
            summary["open"],
        )

    with summary_col3:

        st.metric(
            "🟡 In Progress",
            summary["in_progress"],
        )

    with summary_col4:

        st.metric(
            "🟢 Resolved",
            summary["resolved"],
        )

    with summary_col5:

        st.metric(
            "🔴 High Priority",
            summary["high_priority"],
        )

    st.divider()

    # ========================================================
    # LOAD CUSTOMER TICKETS
    # ========================================================

    try:

        tickets = get_customer_tickets(
            customer_email
        )

    except Exception as error:

        st.error(
            f"❌ Could not load your tickets: "
            f"{error}"
        )

        return

    # ========================================================
    # NO TICKETS
    # ========================================================

    if not tickets:

        st.info(
            "📭 You don't have any tickets yet."
        )

        st.write(
            "Create a support ticket to get help "
            "from our support team."
        )

        return

    # ========================================================
    # SEARCH
    # ========================================================

    search_text = st.text_input(
        "🔎 Search My Tickets",
        placeholder=(
            "Search by ticket ID, subject, "
            "category, priority, or status..."
        ),
        key="customer_ticket_search",
    ).strip().lower()

    # ========================================================
    # FILTERS
    # ========================================================

    filter_col1, filter_col2, filter_col3 = (
        st.columns(3)
    )

    with filter_col1:

        selected_status = st.selectbox(
            "Status",
            [
                "All",
                "Open",
                "In Progress",
                "Resolved",
            ],
            key="customer_status_filter",
        )

    with filter_col2:

        selected_priority = st.selectbox(
            "Priority",
            [
                "All",
                "High",
                "Medium",
                "Low",
            ],
            key="customer_priority_filter",
        )

    with filter_col3:

        selected_category = st.selectbox(
            "Category",
            [
                "All",
                "Hardware",
                "Software",
                "Network",
                "Access",
                "Security",
                "Other",
            ],
            key="customer_category_filter",
        )

    # ========================================================
    # FILTER TICKETS
    # ========================================================

    filtered_tickets = []

    for ticket in tickets:

        (
            database_id,
            ticket_id,
            name,
            email,
            subject,
            description,
            category,
            priority,
            status,
            resolution_notes,
        ) = ticket

        searchable_text = (
            f"{ticket_id} "
            f"{subject} "
            f"{description} "
            f"{category} "
            f"{priority} "
            f"{status}"
        ).lower()

        matches_search = (
            not search_text
            or search_text in searchable_text
        )

        matches_status = (
            selected_status == "All"
            or status == selected_status
        )

        matches_priority = (
            selected_priority == "All"
            or priority == selected_priority
        )

        matches_category = (
            selected_category == "All"
            or category == selected_category
        )

        if (
            matches_search
            and matches_status
            and matches_priority
            and matches_category
        ):

            filtered_tickets.append(
                ticket
            )

    st.caption(
        f"Showing {len(filtered_tickets)} "
        f"of {len(tickets)} ticket(s)"
    )

    # ========================================================
    # NO FILTER RESULTS
    # ========================================================

    if not filtered_tickets:

        st.warning(
            "🔎 No tickets match your search "
            "or selected filters."
        )

        return

    # ========================================================
    # SELECTED TICKET
    # ========================================================

    if (
        "selected_customer_ticket"
        not in st.session_state
    ):

        st.session_state[
            "selected_customer_ticket"
        ] = filtered_tickets[0][0]

    selected_database_id = (
        st.session_state[
            "selected_customer_ticket"
        ]
    )

    selected_ticket = None

    for ticket in filtered_tickets:

        if ticket[0] == selected_database_id:

            selected_ticket = ticket

            break

    if selected_ticket is None:

        selected_ticket = filtered_tickets[0]

        st.session_state[
            "selected_customer_ticket"
        ] = selected_ticket[0]

    # ========================================================
    # TWO-COLUMN LAYOUT
    # ========================================================

    ticket_column, detail_column = st.columns(
        [1, 2],
        gap="large",
    )

    # ========================================================
    # LEFT — TICKET LIST
    # ========================================================

    with ticket_column:

        st.subheader(
            "🎫 My Tickets"
        )

        for ticket in filtered_tickets:

            (
                database_id,
                ticket_id,
                name,
                email,
                subject,
                description,
                category,
                priority,
                status,
                resolution_notes,
            ) = ticket

            p_icon = priority_icon(
                priority
            )

            s_icon = status_icon(
                status
            )

            with st.container(
                border=True
            ):

                st.markdown(
                    f"### {p_icon} {subject}"
                )

                st.caption(
                    f"🎫 #{ticket_id}"
                )

                st.caption(
                    f"{s_icon} {status}  •  "
                    f"{p_icon} {priority}"
                )

                st.caption(
                    f"📁 {category}"
                )

                if st.button(
                    "View Ticket",
                    key=f"customer_ticket_{database_id}",
                    use_container_width=True,
                ):

                    st.session_state[
                        "selected_customer_ticket"
                    ] = database_id

                    st.rerun()

    # ========================================================
    # SELECTED TICKET DETAILS
    # ========================================================

    (
        database_id,
        ticket_id,
        name,
        email,
        subject,
        description,
        category,
        priority,
        status,
        resolution_notes,
    ) = selected_ticket

    # ========================================================
    # SECURITY CHECK
    # ========================================================

    try:

        ticket_details = (
            get_customer_ticket_details(
                ticket_id,
                customer_email,
            )
        )

    except Exception as error:

        st.error(
            f"❌ Could not load ticket details: "
            f"{error}"
        )

        return

    if not ticket_details:

        st.error(
            "❌ This ticket could not be found "
            "or does not belong to your account."
        )

        return

    # ========================================================
    # EXTRACT SECURE DATA
    # ========================================================

    secure_ticket = ticket_details[
        "ticket"
    ]

    assigned_team = ticket_details[
        "assigned_team"
    ]

    sla = ticket_details[
        "sla"
    ]

    history = ticket_details[
        "history"
    ]

    # ========================================================
    # RIGHT COLUMN
    # ========================================================

    with detail_column:

        st.caption(
            f"🎫 Ticket #{secure_ticket[1]}"
        )

        st.title(
            secure_ticket[4]
        )

        # ----------------------------------------------------
        # TICKET SUMMARY
        # ----------------------------------------------------

        detail_col1, detail_col2, detail_col3, detail_col4 = (
            st.columns(4)
        )

        with detail_col1:

            st.write(
                f"{priority_icon(secure_ticket[7])} "
                f"**Priority**"
            )

            st.write(
                secure_ticket[7]
            )

        with detail_col2:

            st.write(
                f"{status_icon(secure_ticket[8])} "
                f"**Status**"
            )

            st.write(
                secure_ticket[8]
            )

        with detail_col3:

            st.write(
                "📁 **Category**"
            )

            st.write(
                secure_ticket[6]
            )

        with detail_col4:

            st.write(
                "👥 **Support Team**"
            )

            st.write(
                assigned_team
            )

        # ----------------------------------------------------
        # CUSTOMER ISSUE
        # ----------------------------------------------------

        st.divider()

        st.subheader(
            "📋 Your Issue"
        )

        st.info(
            secure_ticket[5]
        )

        # ----------------------------------------------------
        # SLA
        # ----------------------------------------------------

        st.divider()

        st.subheader(
            "⏱️ SLA Information"
        )

        if sla:

            (
                sla_ticket_id,
                response_due,
                resolution_due,
                created_at,
            ) = sla

            sla_col1, sla_col2 = (
                st.columns(2)
            )

            with sla_col1:

                st.write(
                    "**Response Due**"
                )

                st.write(
                    format_due_time(
                        response_due
                    )
                )

            with sla_col2:

                st.write(
                    "**Resolution Due**"
                )

                st.write(
                    format_due_time(
                        resolution_due
                    )
                )

        else:

            st.info(
                "⏱️ SLA information is not available "
                "for this ticket."
            )

        # ----------------------------------------------------
        # RESOLUTION
        # ----------------------------------------------------

        st.divider()

        st.subheader(
            "📝 Resolution"
        )

        if secure_ticket[9]:

            st.success(
                secure_ticket[9]
            )

        else:

            st.caption(
                "No resolution has been recorded yet."
            )

        # ----------------------------------------------------
        # ACTIVITY HISTORY
        # ----------------------------------------------------

        st.divider()

        st.subheader(
            "📜 Ticket Activity"
        )

        if history:

            for (
                action,
                details,
                created_at,
            ) in history:

                if action == "Ticket Created":

                    icon = "🎫"

                elif action == "Ticket Assigned":

                    icon = "👥"

                elif action == "Ticket Reassigned":

                    icon = "🔄"

                elif action == "SLA Created":

                    icon = "⏱️"

                elif action == "Status Changed":

                    icon = "🔄"

                elif action == "Resolution Notes Updated":

                    icon = "📝"

                elif action == "Ticket Resolved":

                    icon = "✅"

                else:

                    icon = "📌"

                with st.container(
                    border=True
                ):

                    st.markdown(
                        f"**{icon} {action}**"
                    )

                    st.caption(
                        format_due_time(
                            created_at
                        )
                    )

                    if details:

                        st.write(
                            details
                        )

        else:

            st.info(
                "📭 No activity is available."
            )