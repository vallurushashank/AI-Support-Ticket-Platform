import streamlit as st
from datetime import datetime

from database import (
    get_customer_tickets,
    get_customer_ticket_details,
    get_customer_ticket_summary,
    save_ticket,
    get_ticket_assignment,
    get_ticket_sla,
)


# ============================================================
# CUSTOMER PORTAL
# ============================================================

def show_customer_portal():

    st.header("👤 Customer Portal")

    st.write(
        "View your support tickets, track their progress, "
        "check SLA information, and review ticket history."
    )

    st.divider()

    # ========================================================
    # CUSTOMER LOGIN / EMAIL
    # ========================================================

    st.subheader("🔐 Customer Access")

    customer_email = st.text_input(
        "Email Address",
        placeholder="Enter the email address used when submitting your ticket",
        key="customer_portal_email",
    ).strip()

    if not customer_email:

        st.info(
            "📧 Enter your email address to view your support tickets."
        )

        return

    # ========================================================
    # LOAD CUSTOMER TICKETS
    # ========================================================

    try:

        tickets = get_customer_tickets(
            customer_email
        )

    except Exception as error:

        st.error(
            f"❌ Could not load your tickets: {error}"
        )

        return

    if not tickets:

        st.warning(
            "📭 No tickets were found for this email address."
        )

        st.caption(
            "Please make sure you entered the same email "
            "address used when creating the ticket."
        )

        return

    # ========================================================
    # CUSTOMER SUMMARY
    # ========================================================

    try:

        summary = get_customer_ticket_summary(
            customer_email
        )

    except Exception:

        summary = {
            "total": len(tickets),
            "open": 0,
            "in_progress": 0,
            "resolved": 0,
            "high_priority": 0,
        }

    st.subheader("📊 Ticket Summary")

    summary_col1, summary_col2, summary_col3, summary_col4 = (
        st.columns(4)
    )

    with summary_col1:

        st.metric(
            "🎫 Total Tickets",
            summary.get("total", 0),
        )

    with summary_col2:

        st.metric(
            "🔵 Open",
            summary.get("open", 0),
        )

    with summary_col3:

        st.metric(
            "🟡 In Progress",
            summary.get("in_progress", 0),
        )

    with summary_col4:

        st.metric(
            "🟢 Resolved",
            summary.get("resolved", 0),
        )

    if summary.get("high_priority", 0) > 0:

        st.warning(
            f"🔴 You have "
            f"{summary['high_priority']} high-priority ticket(s)."
        )

    st.divider()

    # ========================================================
    # SESSION STATE
    # ========================================================

    if (
        "selected_customer_ticket"
        not in st.session_state
    ):

        st.session_state[
            "selected_customer_ticket"
        ] = tickets[0][1]

    # ========================================================
    # SEARCH / FILTER
    # ========================================================

    filter_col1, filter_col2 = st.columns(2)

    with filter_col1:

        search_text = st.text_input(
            "🔎 Search Tickets",
            placeholder="Search ticket ID, subject, category...",
            key="customer_ticket_search",
        ).strip().lower()

    with filter_col2:

        selected_status = st.selectbox(
            "Status",
            [
                "All",
                "Open",
                "In Progress",
                "Resolved",
            ],
            key="customer_ticket_status_filter",
        )

    # ========================================================
    # FILTER CUSTOMER TICKETS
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

        if matches_search and matches_status:

            filtered_tickets.append(
                ticket
            )

    st.caption(
        f"Showing {len(filtered_tickets)} "
        f"of {len(tickets)} ticket(s)"
    )

    if not filtered_tickets:

        st.warning(
            "🔎 No tickets match your search or filter."
        )

        return

    st.divider()

    # ========================================================
    # TWO COLUMN LAYOUT
    # ========================================================

    ticket_column, detail_column = st.columns(
        [1, 2],
        gap="large",
    )

    # ========================================================
    # LEFT COLUMN
    # ========================================================

    with ticket_column:

        st.subheader("🎫 My Tickets")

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

            if priority == "High":

                priority_icon = "🔴"

            elif priority == "Medium":

                priority_icon = "🟡"

            else:

                priority_icon = "🟢"

            if status == "Open":

                status_icon = "🔵"

            elif status == "In Progress":

                status_icon = "🟡"

            else:

                status_icon = "🟢"

            with st.container(
                border=True
            ):

                st.markdown(
                    f"### {priority_icon} {subject}"
                )

                st.caption(
                    f"🎫 #{ticket_id}"
                )

                st.caption(
                    f"📁 {category} • "
                    f"{priority_icon} {priority}"
                )

                st.caption(
                    f"{status_icon} {status}"
                )

                if st.button(
                    "Open Ticket",
                    key=f"customer_open_{database_id}",
                    use_container_width=True,
                ):

                    st.session_state[
                        "selected_customer_ticket"
                    ] = ticket_id

                    st.rerun()

    # ========================================================
    # FIND SELECTED TICKET
    # ========================================================

    selected_ticket = None

    selected_ticket_id = (
        st.session_state[
            "selected_customer_ticket"
        ]
    )

    for ticket in filtered_tickets:

        if ticket[1] == selected_ticket_id:

            selected_ticket = ticket

            break

    if selected_ticket is None:

        selected_ticket = filtered_tickets[0]

        st.session_state[
            "selected_customer_ticket"
        ] = selected_ticket[1]

    # ========================================================
    # UNPACK SELECTED TICKET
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
    # LOAD COMPLETE TICKET DETAILS
    # ========================================================

    try:

        ticket_details = get_customer_ticket_details(
            ticket_id,
            customer_email,
        )

    except Exception as error:

        ticket_details = None

        st.error(
            f"❌ Could not load ticket details: {error}"
        )

    # ========================================================
    # RIGHT COLUMN
    # ========================================================

    with detail_column:

        st.caption(
            f"🎫 Ticket #{ticket_id}"
        )

        st.markdown(
            f"# {subject}"
        )

        # ====================================================
        # TICKET SUMMARY
        # ====================================================

        detail_col1, detail_col2, detail_col3 = (
            st.columns(3)
        )

        with detail_col1:

            st.write(
                f"**Status**\n\n{status}"
            )

        with detail_col2:

            st.write(
                f"**Priority**\n\n{priority}"
            )

        with detail_col3:

            st.write(
                f"**Category**\n\n{category}"
            )

        st.divider()

        # ====================================================
        # CUSTOMER ISSUE
        # ====================================================

        st.subheader(
            "📋 Your Issue"
        )

        st.info(
            description
        )

        # ====================================================
        # ASSIGNED TEAM
        # ====================================================

        st.subheader(
            "👥 Support Team"
        )

        try:

            assigned_team = get_ticket_assignment(
                ticket_id
            )

        except Exception:

            assigned_team = "Unassigned"

        if not assigned_team:

            assigned_team = "Unassigned"

        st.success(
            f"Assigned Team: **{assigned_team}**"
        )

        # ====================================================
        # SLA INFORMATION
        # ====================================================

        st.divider()

        st.subheader(
            "⏱️ SLA Information"
        )

        try:

            sla = get_ticket_sla(
                ticket_id
            )

        except Exception:

            sla = None

        if sla:

            (
                sla_ticket_id,
                response_due,
                resolution_due,
                created_at,
            ) = sla

            sla_col1, sla_col2 = st.columns(2)

            with sla_col1:

                st.write(
                    "**Response Due**"
                )

                st.write(
                    format_datetime(
                        response_due
                    )
                )

            with sla_col2:

                st.write(
                    "**Resolution Due**"
                )

                st.write(
                    format_datetime(
                        resolution_due
                    )
                )

        else:

            st.info(
                "⏱️ SLA information is not available."
            )

        # ====================================================
        # RESOLUTION NOTES
        # ====================================================

        st.divider()

        st.subheader(
            "📝 Resolution"
        )

        if resolution_notes:

            st.success(
                resolution_notes
            )

        elif status == "Resolved":

            st.info(
                "This ticket has been resolved."
            )

        else:

            st.info(
                "No resolution notes have been added yet."
            )

        # ====================================================
        # TICKET HISTORY
        # ====================================================

        st.divider()

        st.subheader(
            "📜 Ticket Activity"
        )

        if ticket_details:

            history = ticket_details.get(
                "history",
                [],
            )

        else:

            history = []

        if history:

            for (
                action,
                details,
                created_at,
            ) in history:

                activity_icon = get_activity_icon(
                    action
                )

                with st.container(
                    border=True
                ):

                    st.markdown(
                        f"### {activity_icon} {action}"
                    )

                    st.caption(
                        format_datetime(
                            created_at
                        )
                    )

                    if details:

                        st.write(
                            details
                        )

        else:

            st.info(
                "📭 No ticket activity is available."
            )

    # ========================================================
    # NEW SUPPORT TICKET
    # ========================================================

    st.divider()

    with st.expander(
        "➕ Create New Support Ticket"
    ):

        st.subheader(
            "Submit a New Issue"
        )

        new_name = st.text_input(
            "Name",
            value=name,
            key="customer_new_ticket_name",
        )

        new_subject = st.text_input(
            "Subject",
            placeholder="Briefly describe your issue",
            key="customer_new_ticket_subject",
        )

        new_description = st.text_area(
            "Description",
            placeholder=(
                "Describe the issue in detail..."
            ),
            height=160,
            key="customer_new_ticket_description",
        )

        new_category = st.selectbox(
            "Category",
            [
                "Hardware",
                "Software",
                "Network",
                "Access",
                "Security",
                "Other",
            ],
            key="customer_new_ticket_category",
        )

        new_priority = st.selectbox(
            "Priority",
            [
                "Low",
                "Medium",
                "High",
            ],
            key="customer_new_ticket_priority",
        )

        if st.button(
            "🚀 Submit Support Ticket",
            use_container_width=True,
            key="customer_submit_ticket",
        ):

            if not new_name.strip():

                st.error(
                    "❌ Name is required."
                )

            elif not new_subject.strip():

                st.error(
                    "❌ Subject is required."
                )

            elif not new_description.strip():

                st.error(
                    "❌ Description is required."
                )

            else:

                new_ticket_id = generate_ticket_id()

                ticket_data = {
                    "ticket_id": new_ticket_id,
                    "name": new_name.strip(),
                    "email": customer_email,
                    "subject": new_subject.strip(),
                    "description": new_description.strip(),
                    "category": new_category,
                    "priority": new_priority,
                    "status": "Open",
                    "resolution_notes": "",
                }

                try:

                    save_ticket(
                        ticket_data
                    )

                    st.success(
                        f"✅ Ticket created successfully!"
                    )

                    st.info(
                        f"🎫 Your Ticket ID is "
                        f"**{new_ticket_id}**"
                    )

                    st.session_state[
                        "selected_customer_ticket"
                    ] = new_ticket_id

                    st.rerun()

                except Exception as error:

                    st.error(
                        f"❌ Could not create ticket: "
                        f"{error}"
                    )


# ============================================================
# GENERATE TICKET ID
# ============================================================

def generate_ticket_id():

    timestamp = datetime.now().strftime(
        "%Y%m%d%H%M%S"
    )

    return f"TKT-{timestamp}"


# ============================================================
# FORMAT DATETIME
# ============================================================

def format_datetime(value):

    if not value:

        return "Not available"

    try:

        if isinstance(
            value,
            datetime,
        ):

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
# ACTIVITY ICON
# ============================================================

def get_activity_icon(action):

    if action == "Ticket Created":

        return "🎫"

    if action == "Ticket Assigned":

        return "👥"

    if action == "Ticket Reassigned":

        return "🔄"

    if action == "SLA Created":

        return "⏱️"

    if action == "Status Changed":

        return "🔄"

    if action == "Resolution Notes Updated":

        return "📝"

    if action == "Ticket Resolved":

        return "✅"

    return "📌"