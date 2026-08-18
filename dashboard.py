import streamlit as st

from database import (
    get_tickets,
    get_ticket_assignment,
    get_ticket_sla,
)

from datetime import datetime

import pandas as pd


# ============================================================
# SLA STATUS
# ============================================================

def get_sla_status(resolution_due, status):

    if status == "Resolved":
        return "Resolved"

    if not resolution_due:
        return "SLA Not Available"

    try:

        due_time = datetime.fromisoformat(
            str(resolution_due)
        )

        now = datetime.now()

        remaining_seconds = (
            due_time - now
        ).total_seconds()

        if remaining_seconds <= 0:
            return "SLA Breached"

        if remaining_seconds <= 3600:
            return "SLA Approaching"

        return "SLA On Track"

    except Exception:

        return "SLA Not Available"


# ============================================================
# FORMAT DATE
# ============================================================

def format_datetime(value):

    if not value:
        return "Not available"

    try:

        dt = datetime.fromisoformat(
            str(value)
        )

        return dt.strftime(
            "%d %b %Y, %I:%M %p"
        )

    except Exception:

        return str(value)


# ============================================================
# DASHBOARD
# ============================================================

def show_dashboard():

    st.header("📊 SupportIQ Dashboard")

    st.write(
        "Monitor ticket volume, workload, priorities, "
        "and SLA performance from one place."
    )

    # ========================================================
    # REFRESH BUTTON
    # ========================================================

    refresh_col1, refresh_col2 = st.columns(
        [6, 1]
    )

    with refresh_col2:

        if st.button(
            "🔄 Refresh",
            use_container_width=True,
        ):

            st.rerun()

    st.divider()

    # ========================================================
    # LOAD TICKETS
    # ========================================================

    try:

        tickets = get_tickets()

    except Exception as error:

        st.error(
            f"❌ Could not load dashboard data: {error}"
        )

        return

    if not tickets:

        st.info(
            "📭 No tickets available yet."
        )

        return

    # ========================================================
    # BASIC METRICS
    # ========================================================

    total_tickets = len(tickets)

    open_tickets = sum(
        1
        for ticket in tickets
        if ticket[8] == "Open"
    )

    in_progress = sum(
        1
        for ticket in tickets
        if ticket[8] == "In Progress"
    )

    resolved = sum(
        1
        for ticket in tickets
        if ticket[8] == "Resolved"
    )

    high_priority = sum(
        1
        for ticket in tickets
        if ticket[7] == "High"
    )

    # ========================================================
    # MAIN METRICS
    # ========================================================

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:

        st.metric(
            "🎫 Total Tickets",
            total_tickets,
        )

    with col2:

        st.metric(
            "🔵 Open",
            open_tickets,
        )

    with col3:

        st.metric(
            "🟡 In Progress",
            in_progress,
        )

    with col4:

        st.metric(
            "🟢 Resolved",
            resolved,
        )

    with col5:

        st.metric(
            "🔴 High Priority",
            high_priority,
        )

    st.divider()

    # ========================================================
    # BUILD SLA INFORMATION
    # ========================================================

    sla_records = []

    sla_on_track = 0
    sla_approaching = 0
    sla_breached = 0

    for ticket in tickets:

        ticket_id = ticket[1]
        subject = ticket[4]
        category = ticket[6]
        priority = ticket[7]
        status = ticket[8]

        assigned_team = get_ticket_assignment(
            ticket_id
        )

        if not assigned_team:

            assigned_team = "Unassigned"

        sla = get_ticket_sla(
            ticket_id
        )

        response_due = None
        resolution_due = None

        if sla:

            response_due = sla[1]
            resolution_due = sla[2]

        sla_status = get_sla_status(
            resolution_due,
            status,
        )

        if sla_status == "SLA On Track":

            sla_on_track += 1

        elif sla_status == "SLA Approaching":

            sla_approaching += 1

        elif sla_status == "SLA Breached":

            sla_breached += 1

        sla_records.append(
            {
                "ticket_id": ticket_id,
                "subject": subject,
                "category": category,
                "priority": priority,
                "status": status,
                "assigned_team": assigned_team,
                "response_due": response_due,
                "resolution_due": resolution_due,
                "sla_status": sla_status,
            }
        )

    # ========================================================
    # SLA METRICS
    # ========================================================

    st.subheader(
        "⏱️ SLA Performance"
    )

    sla1, sla2, sla3 = st.columns(3)

    with sla1:

        st.metric(
            "🟢 SLA On Track",
            sla_on_track,
        )

    with sla2:

        st.metric(
            "🟡 SLA Approaching",
            sla_approaching,
        )

    with sla3:

        st.metric(
            "🔴 SLA Breached",
            sla_breached,
        )

    st.divider()

    # ========================================================
    # MANAGEMENT SUMMARY
    # ========================================================

    st.subheader(
        "🧠 Management Summary"
    )

    unresolved = (
        open_tickets +
        in_progress
    )

    if total_tickets > 0:

        resolution_rate = (
            resolved / total_tickets
        ) * 100

    else:

        resolution_rate = 0

    summary_col1, summary_col2, summary_col3, summary_col4 = (
        st.columns(4)
    )

    with summary_col1:

        st.metric(
            "Unresolved Tickets",
            unresolved,
        )

    with summary_col2:

        st.metric(
            "Resolution Rate",
            f"{resolution_rate:.1f}%",
        )

    with summary_col3:

        st.metric(
            "SLA Breaches",
            sla_breached,
        )

    with summary_col4:

        active_high_priority = sum(
            1
            for ticket in tickets
            if ticket[7] == "High"
            and ticket[8] != "Resolved"
        )

        st.metric(
            "Active High Priority",
            active_high_priority,
        )

    # ========================================================
    # MANAGEMENT ALERTS
    # ========================================================

    if sla_breached > 0:

        st.error(
            f"🚨 {sla_breached} ticket(s) have breached "
            f"their SLA and require immediate attention."
        )

    elif sla_approaching > 0:

        st.warning(
            f"⚠️ {sla_approaching} ticket(s) are "
            f"approaching their SLA deadline."
        )

    else:

        st.success(
            "✅ No active SLA risks detected."
        )

    st.divider()

    # ========================================================
    # CRITICAL TICKETS
    # ========================================================

    st.subheader(
        "🚨 Critical Tickets"
    )

    critical_tickets = []

    for record in sla_records:

        is_high_priority = (
            record["priority"] == "High"
            and record["status"] != "Resolved"
        )

        is_sla_breached = (
            record["sla_status"] == "SLA Breached"
        )

        if (
            is_high_priority
            or is_sla_breached
        ):

            critical_tickets.append(
                record
            )

    if not critical_tickets:

        st.success(
            "✅ No critical tickets require immediate attention."
        )

    else:

        critical_data = []

        for record in critical_tickets:

            critical_data.append(
                {
                    "Ticket ID": record["ticket_id"],
                    "Subject": record["subject"],
                    "Category": record["category"],
                    "Priority": record["priority"],
                    "Status": record["status"],
                    "Assigned Team": record["assigned_team"],
                    "SLA Status": record["sla_status"],
                    "Resolution Due": format_datetime(
                        record["resolution_due"]
                    ),
                }
            )

        critical_dataframe = pd.DataFrame(
            critical_data
        )

        st.dataframe(
            critical_dataframe,
            use_container_width=True,
            hide_index=True,
        )

    st.divider()

    # ========================================================
    # STATUS DISTRIBUTION
    # ========================================================

    st.subheader(
        "📈 Ticket Status"
    )

    status_data = {
        "Open": open_tickets,
        "In Progress": in_progress,
        "Resolved": resolved,
    }

    st.bar_chart(
        status_data
    )

    st.divider()

    # ========================================================
    # CATEGORY DISTRIBUTION
    # ========================================================

    st.subheader(
        "📁 Tickets by Category"
    )

    category_counts = {}

    for ticket in tickets:

        category = ticket[6]

        if category not in category_counts:

            category_counts[category] = 0

        category_counts[category] += 1

    st.bar_chart(
        category_counts
    )

    st.divider()

    # ========================================================
    # PRIORITY DISTRIBUTION
    # ========================================================

    st.subheader(
        "🔥 Tickets by Priority"
    )

    priority_counts = {}

    for ticket in tickets:

        priority = ticket[7]

        if priority not in priority_counts:

            priority_counts[priority] = 0

        priority_counts[priority] += 1

    st.bar_chart(
        priority_counts
    )

    st.divider()

    # ========================================================
    # TEAM WORKLOAD
    # ========================================================

    st.subheader(
        "👥 Team Workload"
    )

    team_data = {}

    for ticket in tickets:

        ticket_id = ticket[1]

        team = get_ticket_assignment(
            ticket_id
        )

        if not team:

            team = "Unassigned"

        if team not in team_data:

            team_data[team] = {
                "Total": 0,
                "Open": 0,
                "In Progress": 0,
                "Resolved": 0,
            }

        team_data[team]["Total"] += 1

        status = ticket[8]

        if status == "Open":

            team_data[team]["Open"] += 1

        elif status == "In Progress":

            team_data[team]["In Progress"] += 1

        elif status == "Resolved":

            team_data[team]["Resolved"] += 1

    team_table = []

    for team, counts in team_data.items():

        team_table.append(
            {
                "Team": team,
                "Total Tickets": counts["Total"],
                "Open": counts["Open"],
                "In Progress": counts["In Progress"],
                "Resolved": counts["Resolved"],
            }
        )

    team_dataframe = pd.DataFrame(
        team_table
    )

    st.dataframe(
        team_dataframe,
        use_container_width=True,
        hide_index=True,
    )

    st.bar_chart(
        {
            team: counts["Total"]
            for team, counts in team_data.items()
        }
    )

    st.divider()

    # ========================================================
    # SLA RISK TABLE
    # ========================================================

    st.subheader(
        "⚠️ SLA Risk Monitor"
    )

    risk_records = [
        record
        for record in sla_records
        if record["sla_status"] in [
            "SLA Approaching",
            "SLA Breached",
        ]
        and record["status"] != "Resolved"
    ]

    if not risk_records:

        st.success(
            "✅ No active SLA risks."
        )

    else:

        risk_data = []

        for record in risk_records:

            risk_data.append(
                {
                    "Ticket ID": record["ticket_id"],
                    "Subject": record["subject"],
                    "Priority": record["priority"],
                    "Assigned Team": record["assigned_team"],
                    "Status": record["status"],
                    "Resolution Due": format_datetime(
                        record["resolution_due"]
                    ),
                    "SLA Status": record["sla_status"],
                }
            )

        risk_dataframe = pd.DataFrame(
            risk_data
        )

        st.dataframe(
            risk_dataframe,
            use_container_width=True,
            hide_index=True,
        )

    st.divider()

    # ========================================================
    # ALL TICKETS SUMMARY
    # ========================================================

    st.subheader(
        "🎫 Ticket Overview"
    )

    overview_data = []

    for ticket in tickets:

        ticket_id = ticket[1]
        name = ticket[2]
        subject = ticket[4]
        category = ticket[6]
        priority = ticket[7]
        status = ticket[8]

        assigned_team = get_ticket_assignment(
            ticket_id
        )

        if not assigned_team:

            assigned_team = "Unassigned"

        sla_status = "SLA Not Available"

        for record in sla_records:

            if record["ticket_id"] == ticket_id:

                sla_status = record["sla_status"]

                break

        overview_data.append(
            {
                "Ticket ID": ticket_id,
                "Requester": name,
                "Subject": subject,
                "Category": category,
                "Priority": priority,
                "Status": status,
                "Assigned Team": assigned_team,
                "SLA": sla_status,
            }
        )

    overview_dataframe = pd.DataFrame(
        overview_data
    )

    st.dataframe(
        overview_dataframe,
        use_container_width=True,
        hide_index=True,
    )

    # ========================================================
    # FOOTER INFORMATION
    # ========================================================

    st.divider()

    st.caption(
        "SupportIQ Dashboard | "
        f"{total_tickets} total ticket(s) | "
        f"{unresolved} unresolved | "
        f"{sla_breached} SLA breach(es)"
    )