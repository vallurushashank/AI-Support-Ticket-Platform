import streamlit as st
from collections import Counter, defaultdict

from database import (
    get_tickets,
    get_ticket_assignment,
    get_ticket_sla,
    get_ticket_history,
    get_knowledge_articles,
    save_knowledge_article,
    update_ticket,
)

from analytics import (
    get_dashboard_summary,
    get_status_distribution,
    get_priority_distribution,
    get_category_distribution,
    get_team_workload,
    get_team_performance,
    get_category_performance,
    get_high_priority_open_tickets,
    get_recent_tickets,
    get_activity_statistics,
)

from sla_engine import analyze_sla


# ============================================================
# ADMIN DASHBOARD
# ============================================================

def show_admin_dashboard():

    st.header("📊 Admin Dashboard")

    st.write(
        "Monitor SupportIQ ticket operations, SLA performance, "
        "support teams, analytics, and knowledge-base activity."
    )

    # ========================================================
    # ADMIN TABS
    # ========================================================

    tab1, tab2, tab3 = st.tabs(
        [
            "📊 Overview",
            "🎫 Ticket Management",
            "📈 Analytics",
        ]
    )

    # ========================================================
    # OVERVIEW
    # ========================================================

    with tab1:

        show_admin_overview()

    # ========================================================
    # TICKET MANAGEMENT
    # ========================================================

    with tab2:

        show_ticket_management()

    # ========================================================
    # ANALYTICS
    # ========================================================

    with tab3:

        show_analytics_dashboard()


# ============================================================
# ADMIN OVERVIEW
# ============================================================

def show_admin_overview():

    try:

        tickets = get_tickets()

    except Exception as error:

        st.error(
            f"❌ Could not load tickets: {error}"
        )

        return

    if not tickets:

        st.info(
            "📭 No tickets are available yet."
        )

        show_knowledge_base_management()

        return

    # ========================================================
    # BASIC COUNTS
    # ========================================================

    total_tickets = len(tickets)

    open_tickets = sum(
        1
        for ticket in tickets
        if ticket[8] == "Open"
    )

    in_progress_tickets = sum(
        1
        for ticket in tickets
        if ticket[8] == "In Progress"
    )

    resolved_tickets = sum(
        1
        for ticket in tickets
        if ticket[8] == "Resolved"
    )

    high_priority = sum(
        1
        for ticket in tickets
        if ticket[7] == "High"
    )

    medium_priority = sum(
        1
        for ticket in tickets
        if ticket[7] == "Medium"
    )

    low_priority = sum(
        1
        for ticket in tickets
        if ticket[7] == "Low"
    )

    # ========================================================
    # SLA COUNTS
    # ========================================================

    sla_on_track = 0
    sla_approaching = 0
    sla_breached = 0
    sla_unavailable = 0

    for ticket in tickets:

        ticket_id = ticket[1]
        status = ticket[8]

        try:

            sla_data = get_ticket_sla(
                ticket_id
            )

            if not sla_data:

                sla_unavailable += 1
                continue

            resolution_due = sla_data[2]

            result = analyze_sla(
                resolution_due,
                status,
            )

            sla_status = result.get(
                "status",
                "SLA Not Available",
            )

            if sla_status == "SLA On Track":

                sla_on_track += 1

            elif sla_status == "SLA Approaching":

                sla_approaching += 1

            elif sla_status == "SLA Breached":

                sla_breached += 1

            else:

                sla_unavailable += 1

        except Exception:

            sla_unavailable += 1

    # ========================================================
    # TICKET OVERVIEW
    # ========================================================

    st.subheader(
        "🎯 Ticket Overview"
    )

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:

        st.metric(
            "🎫 Total",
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
            in_progress_tickets,
        )

    with col4:

        st.metric(
            "🟢 Resolved",
            resolved_tickets,
        )

    with col5:

        st.metric(
            "🔴 High Priority",
            high_priority,
        )

    # ========================================================
    # RESOLUTION RATE
    # ========================================================

    resolution_rate = (
        resolved_tickets / total_tickets * 100
        if total_tickets
        else 0
    )

    st.caption(
        f"📈 Overall resolution rate: "
        f"**{resolution_rate:.1f}%**"
    )

    st.divider()

    # ========================================================
    # SLA
    # ========================================================

    st.subheader(
        "⏱️ SLA Performance"
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        st.metric(
            "🟢 On Track",
            sla_on_track,
        )

    with col2:

        st.metric(
            "🟡 Approaching",
            sla_approaching,
        )

    with col3:

        st.metric(
            "🔴 Breached",
            sla_breached,
        )

    with col4:

        st.metric(
            "⚪ Unavailable",
            sla_unavailable,
        )

    if sla_breached > 0:

        st.error(
            f"🚨 {sla_breached} ticket(s) have breached their SLA."
        )

    elif sla_approaching > 0:

        st.warning(
            f"⚠️ {sla_approaching} ticket(s) are approaching their SLA."
        )

    else:

        st.success(
            "✅ No active SLA breaches."
        )

    st.divider()

    # ========================================================
    # PRIORITY
    # ========================================================

    st.subheader(
        "🚦 Priority Distribution"
    )

    priority_data = {
        "High": high_priority,
        "Medium": medium_priority,
        "Low": low_priority,
    }

    st.bar_chart(
        priority_data,
        x_label="Priority",
        y_label="Tickets",
    )

    st.divider()

    # ========================================================
    # STATUS
    # ========================================================

    st.subheader(
        "📌 Ticket Status Distribution"
    )

    status_counts = Counter(
        ticket[8]
        for ticket in tickets
    )

    status_data = {
        "Open": status_counts.get(
            "Open",
            0,
        ),
        "In Progress": status_counts.get(
            "In Progress",
            0,
        ),
        "Resolved": status_counts.get(
            "Resolved",
            0,
        ),
    }

    st.bar_chart(
        status_data,
        x_label="Status",
        y_label="Tickets",
    )

    st.divider()

    # ========================================================
    # CATEGORY
    # ========================================================

    st.subheader(
        "📁 Tickets by Category"
    )

    category_counts = Counter()

    for ticket in tickets:

        category = ticket[6] or "Other"

        category_counts[
            category
        ] += 1

    if category_counts:

        st.bar_chart(
            dict(category_counts),
            x_label="Category",
            y_label="Tickets",
        )

    st.divider()

    # ========================================================
    # TEAM PERFORMANCE
    # ========================================================

    st.subheader(
        "👥 Support Team Performance"
    )

    team_data = defaultdict(
        lambda: {
            "total": 0,
            "open": 0,
            "in_progress": 0,
            "resolved": 0,
            "sla_breached": 0,
        }
    )

    for ticket in tickets:

        ticket_id = ticket[1]
        status = ticket[8]

        team = get_assigned_team_safe(
            ticket_id
        )

        team_data[team]["total"] += 1

        if status == "Open":

            team_data[team]["open"] += 1

        elif status == "In Progress":

            team_data[team]["in_progress"] += 1

        elif status == "Resolved":

            team_data[team]["resolved"] += 1

        try:

            sla_data = get_ticket_sla(
                ticket_id
            )

            if sla_data:

                result = analyze_sla(
                    sla_data[2],
                    status,
                )

                if result.get("status") == "SLA Breached":

                    team_data[
                        team
                    ]["sla_breached"] += 1

        except Exception:

            pass

    for team, stats in team_data.items():

        with st.container(
            border=True
        ):

            st.markdown(
                f"### 👥 {team}"
            )

            col1, col2, col3, col4, col5 = (
                st.columns(5)
            )

            with col1:

                st.metric(
                    "Total",
                    stats["total"],
                )

            with col2:

                st.metric(
                    "Open",
                    stats["open"],
                )

            with col3:

                st.metric(
                    "In Progress",
                    stats["in_progress"],
                )

            with col4:

                st.metric(
                    "Resolved",
                    stats["resolved"],
                )

            with col5:

                st.metric(
                    "SLA Breaches",
                    stats["sla_breached"],
                )

    st.divider()

    # ========================================================
    # HIGH PRIORITY QUEUE
    # ========================================================

    st.subheader(
        "🚨 High Priority Queue"
    )

    high_priority_tickets = [
        ticket
        for ticket in tickets
        if ticket[7] == "High"
        and ticket[8] != "Resolved"
    ]

    if high_priority_tickets:

        for ticket in high_priority_tickets:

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

            team = get_assigned_team_safe(
                ticket_id
            )

            with st.container(
                border=True
            ):

                st.markdown(
                    f"### 🔴 #{ticket_id} — {subject}"
                )

                st.caption(
                    f"{category} • {status} • {team}"
                )

                st.write(
                    f"Requester: **{name}**"
                )

    else:

        st.success(
            "✅ No unresolved high-priority tickets."
        )

    st.divider()

    show_knowledge_base_management()


# ============================================================
# TICKET MANAGEMENT
# ============================================================

def show_ticket_management():

    st.header(
        "🎫 Ticket Management"
    )

    st.write(
        "Search, inspect, update, and manage SupportIQ tickets."
    )

    # ========================================================
    # LOAD TICKETS
    # ========================================================

    try:

        tickets = get_tickets()

    except Exception as error:

        st.error(
            f"❌ Could not load tickets: {error}"
        )

        return

    if not tickets:

        st.info(
            "📭 No tickets available."
        )

        return

    # ========================================================
    # SEARCH
    # ========================================================

    search = st.text_input(
        "🔎 Search tickets",
        placeholder=(
            "Search by ticket ID, customer, email, subject, "
            "category, or status..."
        ),
    )

    # ========================================================
    # FILTERS
    # ========================================================

    col1, col2, col3 = st.columns(3)

    with col1:

        status_filter = st.selectbox(
            "Status",
            [
                "All",
                "Open",
                "In Progress",
                "Resolved",
            ],
        )

    with col2:

        priority_filter = st.selectbox(
            "Priority",
            [
                "All",
                "High",
                "Medium",
                "Low",
            ],
        )

    with col3:

        category_options = sorted(
            {
                ticket[6]
                for ticket in tickets
                if ticket[6]
            }
        )

        category_filter = st.selectbox(
            "Category",
            ["All"] + category_options,
        )

    # ========================================================
    # FILTER TICKETS
    # ========================================================

    filtered_tickets = []

    search_text = search.strip().lower()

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

        # ----------------------------------------------------
        # SEARCH
        # ----------------------------------------------------

        if search_text:

            searchable_text = " ".join(
                [
                    str(ticket_id or ""),
                    str(name or ""),
                    str(email or ""),
                    str(subject or ""),
                    str(description or ""),
                    str(category or ""),
                    str(status or ""),
                ]
            ).lower()

            if search_text not in searchable_text:

                continue

        # ----------------------------------------------------
        # STATUS
        # ----------------------------------------------------

        if (
            status_filter != "All"
            and status != status_filter
        ):

            continue

        # ----------------------------------------------------
        # PRIORITY
        # ----------------------------------------------------

        if (
            priority_filter != "All"
            and priority != priority_filter
        ):

            continue

        # ----------------------------------------------------
        # CATEGORY
        # ----------------------------------------------------

        if (
            category_filter != "All"
            and category != category_filter
        ):

            continue

        filtered_tickets.append(
            ticket
        )

    # ========================================================
    # RESULT COUNT
    # ========================================================

    st.caption(
        f"Showing **{len(filtered_tickets)}** "
        f"of **{len(tickets)}** tickets."
    )

    if not filtered_tickets:

        st.warning(
            "No tickets match the selected filters."
        )

        return

    # ========================================================
    # DISPLAY TICKETS
    # ========================================================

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

        # ====================================================
        # PRIORITY ICON
        # ====================================================

        if priority == "High":

            priority_icon = "🔴"

        elif priority == "Medium":

            priority_icon = "🟡"

        else:

            priority_icon = "🟢"

        # ====================================================
        # STATUS ICON
        # ====================================================

        if status == "Resolved":

            status_icon = "🟢"

        elif status == "In Progress":

            status_icon = "🟡"

        else:

            status_icon = "🔵"

        # ====================================================
        # TEAM
        # ====================================================

        assigned_team = get_assigned_team_safe(
            ticket_id
        )

        # ====================================================
        # SLA
        # ====================================================

        sla_text = "SLA unavailable"

        try:

            sla_data = get_ticket_sla(
                ticket_id
            )

            if sla_data:

                sla_result = analyze_sla(
                    sla_data[2],
                    status,
                )

                sla_text = sla_result.get(
                    "status",
                    "SLA unavailable",
                )

        except Exception:

            pass

        # ====================================================
        # TICKET CARD
        # ====================================================

        with st.container(
            border=True
        ):

            st.markdown(
                f"### {priority_icon} "
                f"#{ticket_id} — {subject}"
            )

            st.caption(
                f"{status_icon} {status}  •  "
                f"{priority} Priority  •  "
                f"📁 {category}  •  "
                f"👥 {assigned_team}"
            )

            st.caption(
                f"⏱️ {sla_text}"
            )

            st.write(
                f"**Requester:** {name}  "
                f"({email})"
            )

            if description:

                st.write(
                    f"**Description:** {description}"
                )

            # =================================================
            # EXPANDED MANAGEMENT AREA
            # =================================================

            with st.expander(
                "🔧 Manage Ticket"
            ):

                # ---------------------------------------------
                # CURRENT INFORMATION
                # ---------------------------------------------

                st.write(
                    f"**Ticket ID:** {ticket_id}"
                )

                st.write(
                    f"**Category:** {category}"
                )

                st.write(
                    f"**Priority:** {priority}"
                )

                st.write(
                    f"**Assigned Team:** {assigned_team}"
                )

                # ---------------------------------------------
                # STATUS UPDATE
                # ---------------------------------------------

                new_status = st.selectbox(
                    "Ticket Status",
                    [
                        "Open",
                        "In Progress",
                        "Resolved",
                    ],
                    index=[
                        "Open",
                        "In Progress",
                        "Resolved",
                    ].index(status)
                    if status
                    in [
                        "Open",
                        "In Progress",
                        "Resolved",
                    ]
                    else 0,
                    key=f"status_{database_id}",
                )

                # ---------------------------------------------
                # RESOLUTION NOTES
                # ---------------------------------------------

                new_resolution_notes = st.text_area(
                    "Resolution Notes",
                    value=resolution_notes or "",
                    placeholder=(
                        "Enter troubleshooting performed, "
                        "root cause, and resolution details..."
                    ),
                    height=150,
                    key=f"notes_{database_id}",
                )

                # ---------------------------------------------
                # SAVE BUTTON
                # ---------------------------------------------

                if st.button(
                    "💾 Save Changes",
                    key=f"save_{database_id}",
                    use_container_width=True,
                ):

                    try:

                        update_ticket(
                            database_id,
                            new_status,
                            new_resolution_notes.strip(),
                        )

                        st.success(
                            "✅ Ticket updated successfully."
                        )

                        st.rerun()

                    except Exception as error:

                        st.error(
                            f"❌ Could not update ticket: "
                            f"{error}"
                        )

                # ---------------------------------------------
                # SLA DETAILS
                # ---------------------------------------------

                st.divider()

                st.subheader(
                    "⏱️ SLA Details"
                )

                try:

                    sla_data = get_ticket_sla(
                        ticket_id
                    )

                    if sla_data:

                        (
                            sla_ticket_id,
                            response_due,
                            resolution_due,
                            created_at,
                        ) = sla_data

                        st.write(
                            f"**Response Due:** "
                            f"{response_due}"
                        )

                        st.write(
                            f"**Resolution Due:** "
                            f"{resolution_due}"
                        )

                        st.write(
                            f"**SLA Created:** "
                            f"{created_at}"
                        )

                    else:

                        st.info(
                            "No SLA information available."
                        )

                except Exception as error:

                    st.warning(
                        f"Could not load SLA information: "
                        f"{error}"
                    )

                # ---------------------------------------------
                # ACTIVITY HISTORY
                # ---------------------------------------------

                st.divider()

                st.subheader(
                    "📜 Activity History"
                )

                try:

                    history = get_ticket_history(
                        ticket_id
                    )

                    if history:

                        for (
                            action,
                            details,
                            created_at,
                        ) in history:

                            st.markdown(
                                f"**{action}**"
                            )

                            if details:

                                st.write(
                                    details
                                )

                            st.caption(
                                created_at
                            )

                            st.divider()

                    else:

                        st.info(
                            "No activity history available."
                        )

                except Exception as error:

                    st.warning(
                        f"Could not load ticket history: "
                        f"{error}"
                    )


# ============================================================
# SAFE TEAM LOOKUP
# ============================================================

def get_assigned_team_safe(ticket_id):

    try:

        assigned_team = get_ticket_assignment(
            ticket_id
        )

        if assigned_team:

            return assigned_team

        return "Unassigned"

    except Exception:

        return "Unassigned"


# ============================================================
# KNOWLEDGE BASE MANAGEMENT
# ============================================================

def show_knowledge_base_management():

    st.subheader(
        "📚 Knowledge Base Management"
    )

    try:

        articles = get_knowledge_articles()

    except Exception as error:

        st.error(
            f"❌ Could not load knowledge articles: "
            f"{error}"
        )

        return

    st.metric(
        "📚 Knowledge Articles",
        len(articles),
    )

    # ========================================================
    # ADD ARTICLE
    # ========================================================

    with st.expander(
        "➕ Add Knowledge Article"
    ):

        title = st.text_input(
            "Article Title",
            placeholder=(
                "Example: VPN connection troubleshooting"
            ),
            key="admin_article_title",
        )

        keywords = st.text_input(
            "Keywords",
            placeholder=(
                "vpn, connection, remote access"
            ),
            key="admin_article_keywords",
        )

        solution = st.text_area(
            "Solution",
            placeholder=(
                "Enter troubleshooting steps..."
            ),
            height=180,
            key="admin_article_solution",
        )

        if st.button(
            "💾 Save Knowledge Article",
            use_container_width=True,
            key="admin_save_article",
        ):

            if not title.strip():

                st.error(
                    "❌ Article title is required."
                )

            elif not keywords.strip():

                st.error(
                    "❌ At least one keyword is required."
                )

            elif not solution.strip():

                st.error(
                    "❌ Solution content is required."
                )

            else:

                try:

                    save_knowledge_article(
                        title.strip(),
                        keywords.strip(),
                        solution.strip(),
                    )

                    st.success(
                        "✅ Knowledge article created successfully."
                    )

                    st.rerun()

                except Exception as error:

                    st.error(
                        f"❌ Could not save article: "
                        f"{error}"
                    )

    # ========================================================
    # ARTICLES
    # ========================================================

    if not articles:

        st.info(
            "📭 No knowledge-base articles exist yet."
        )

        return

    for article in articles:

        (
            article_id,
            title,
            keywords,
            solution,
        ) = article

        with st.expander(
            f"📄 {title}"
        ):

            st.caption(
                f"Article ID: {article_id}"
            )

            st.write(
                f"**Keywords:** {keywords}"
            )

            st.write(
                "**Solution:**"
            )

            st.info(
                solution
            )


# ============================================================
# ANALYTICS DASHBOARD
# ============================================================

def show_analytics_dashboard():

    st.header(
        "📈 Analytics & Reporting"
    )

    st.write(
        "Monitor ticket volume, workload, resolution performance, "
        "and SLA performance across SupportIQ."
    )

    # ========================================================
    # SUMMARY
    # ========================================================

    try:

        summary = get_dashboard_summary()

    except Exception as error:

        st.error(
            f"❌ Could not load analytics data: {error}"
        )

        return

    ticket_stats = summary["tickets"]
    sla_stats = summary["sla"]

    resolution_rate = summary[
        "resolution_rate"
    ]

    # ========================================================
    # TOP METRICS
    # ========================================================

    st.subheader(
        "📌 Support Overview"
    )

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:

        st.metric(
            "🎫 Total Tickets",
            ticket_stats["total"],
        )

    with col2:

        st.metric(
            "🔵 Open",
            ticket_stats["open"],
        )

    with col3:

        st.metric(
            "🟡 In Progress",
            ticket_stats["in_progress"],
        )

    with col4:

        st.metric(
            "🟢 Resolved",
            ticket_stats["resolved"],
        )

    with col5:

        st.metric(
            "📈 Resolution Rate",
            f"{resolution_rate}%",
        )

    st.divider()

    # ========================================================
    # SLA
    # ========================================================

    st.subheader(
        "⏱️ SLA Performance"
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        st.metric(
            "🟢 On Track",
            sla_stats["on_track"],
        )

    with col2:

        st.metric(
            "🟡 Approaching",
            sla_stats["approaching"],
        )

    with col3:

        st.metric(
            "🔴 Breached",
            sla_stats["breached"],
        )

    with col4:

        st.metric(
            "⚠️ Breach Rate",
            f"{sla_stats['breach_percentage']}%",
        )

    st.divider()

    # ========================================================
    # STATUS + PRIORITY
    # ========================================================

    col1, col2 = st.columns(2)

    with col1:

        st.subheader(
            "📊 Ticket Status"
        )

        try:

            data = get_status_distribution()

            if data:

                chart_data = {
                    "Status": [
                        row[0]
                        for row in data
                    ],
                    "Tickets": [
                        row[1]
                        for row in data
                    ],
                }

                st.bar_chart(
                    chart_data,
                    x="Status",
                    y="Tickets",
                )

            else:

                st.info(
                    "No status data available."
                )

        except Exception as error:

            st.error(
                f"Could not load status analytics: {error}"
            )

    with col2:

        st.subheader(
            "🚦 Ticket Priority"
        )

        try:

            data = get_priority_distribution()

            if data:

                chart_data = {
                    "Priority": [
                        row[0]
                        for row in data
                    ],
                    "Tickets": [
                        row[1]
                        for row in data
                    ],
                }

                st.bar_chart(
                    chart_data,
                    x="Priority",
                    y="Tickets",
                )

            else:

                st.info(
                    "No priority data available."
                )

        except Exception as error:

            st.error(
                f"Could not load priority analytics: {error}"
            )

    st.divider()

    # ========================================================
    # CATEGORY
    # ========================================================

    st.subheader(
        "📁 Tickets by Category"
    )

    try:

        data = get_category_distribution()

        if data:

            chart_data = {
                "Category": [
                    row[0]
                    for row in data
                ],
                "Tickets": [
                    row[1]
                    for row in data
                ],
            }

            st.bar_chart(
                chart_data,
                x="Category",
                y="Tickets",
            )

        else:

            st.info(
                "No category data available."
            )

    except Exception as error:

        st.error(
            f"Could not load category analytics: {error}"
        )

    st.divider()

    # ========================================================
    # TEAM WORKLOAD
    # ========================================================

    st.subheader(
        "👥 Support Team Workload"
    )

    try:

        data = get_team_workload()

        if data:

            chart_data = {
                "Team": [
                    row[0]
                    for row in data
                ],
                "Tickets": [
                    row[1]
                    for row in data
                ],
            }

            st.bar_chart(
                chart_data,
                x="Team",
                y="Tickets",
            )

        else:

            st.info(
                "No team workload data available."
            )

    except Exception as error:

        st.error(
            f"Could not load team workload: {error}"
        )

    st.divider()

    # ========================================================
    # TEAM PERFORMANCE
    # ========================================================

    st.subheader(
        "🏆 Team Performance"
    )

    try:

        data = get_team_performance()

        if data:

            for row in data:

                (
                    team,
                    total,
                    open_count,
                    in_progress,
                    resolved,
                ) = row

                resolution = (
                    resolved / total * 100
                    if total
                    else 0
                )

                with st.container(
                    border=True
                ):

                    col1, col2, col3, col4, col5 = (
                        st.columns(5)
                    )

                    with col1:

                        st.write(
                            f"**👥 {team}**"
                        )

                    with col2:

                        st.metric(
                            "Total",
                            total,
                        )

                    with col3:

                        st.metric(
                            "Open",
                            open_count,
                        )

                    with col4:

                        st.metric(
                            "Resolved",
                            resolved,
                        )

                    with col5:

                        st.metric(
                            "Resolution",
                            f"{resolution:.1f}%",
                        )

        else:

            st.info(
                "No team performance data available."
            )

    except Exception as error:

        st.error(
            f"Could not load team performance: {error}"
        )

    st.divider()

    # ========================================================
    # CATEGORY PERFORMANCE
    # ========================================================

    st.subheader(
        "📁 Category Performance"
    )

    try:

        data = get_category_performance()

        if data:

            for row in data:

                (
                    category,
                    total,
                    resolved,
                    unresolved,
                ) = row

                resolution = (
                    resolved / total * 100
                    if total
                    else 0
                )

                st.write(
                    f"**{category}** — "
                    f"{total} total • "
                    f"{resolved} resolved • "
                    f"{unresolved} unresolved • "
                    f"{resolution:.1f}% resolution rate"
                )

        else:

            st.info(
                "No category performance data available."
            )

    except Exception as error:

        st.error(
            f"Could not load category performance: {error}"
        )

    st.divider()

    # ========================================================
    # HIGH PRIORITY
    # ========================================================

    st.subheader(
        "🚨 High Priority Open Tickets"
    )

    try:

        data = get_high_priority_open_tickets()

        if data:

            for ticket in data:

                (
                    database_id,
                    ticket_id,
                    customer_name,
                    subject,
                    category,
                    priority,
                    status,
                ) = ticket

                with st.container(
                    border=True
                ):

                    st.markdown(
                        f"### 🔴 #{ticket_id}"
                    )

                    st.write(
                        f"**{subject}**"
                    )

                    st.caption(
                        f"{customer_name} • "
                        f"{category} • "
                        f"{status}"
                    )

        else:

            st.success(
                "✅ No unresolved high-priority tickets."
            )

    except Exception as error:

        st.error(
            f"Could not load high-priority tickets: {error}"
        )

    st.divider()

    # ========================================================
    # RECENT TICKETS
    # ========================================================

    st.subheader(
        "🕒 Recent Tickets"
    )

    try:

        data = get_recent_tickets(10)

        if data:

            for ticket in data:

                (
                    database_id,
                    ticket_id,
                    customer_name,
                    subject,
                    category,
                    priority,
                    status,
                ) = ticket

                st.write(
                    f"🎫 **#{ticket_id}** — "
                    f"{subject} — {status}"
                )

                st.caption(
                    f"{customer_name} • "
                    f"{category} • "
                    f"{priority}"
                )

        else:

            st.info(
                "No recent tickets available."
            )

    except Exception as error:

        st.error(
            f"Could not load recent tickets: {error}"
        )

    st.divider()

    # ========================================================
    # ACTIVITY
    # ========================================================

    st.subheader(
        "📜 Ticket Activity"
    )

    try:

        data = get_activity_statistics()

        if data:

            chart_data = {
                "Activity": [
                    row[0]
                    for row in data
                ],
                "Count": [
                    row[1]
                    for row in data
                ],
            }

            st.bar_chart(
                chart_data,
                x="Activity",
                y="Count",
            )

        else:

            st.info(
                "No ticket activity available."
            )

    except Exception as error:

        st.error(
            f"Could not load activity analytics: {error}"
        )