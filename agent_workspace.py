import inspect
import streamlit as st
from datetime import datetime

from ai_engine import analyze_ticket

from database import (
    get_tickets,
    update_ticket,
    get_ticket_assignment,
    get_ticket_sla,
    save_ticket_assignment,
    get_ticket_history,
)

from knowledge_base import (
    get_recommendation,
    generate_ai_resolution,
)

from assignment_engine import (
    assign_ticket,
    get_assignment_reason,
)

from customer_response import (
    generate_customer_response,
)

from sla_engine import analyze_sla


# ============================================================
# SUPPORT TEAMS
# ============================================================

SUPPORT_TEAMS = [
    "All Teams",
    "Network Support",
    "Application Support",
    "Access Management",
    "Security Team",
    "Hardware Support",
    "Software Support",
    "General Support",
]


# ============================================================
# VISUAL HELPERS
# ============================================================

def priority_icon(priority):
    """Return an icon based on ticket priority."""

    if priority == "High":
        return "🔴"

    if priority == "Medium":
        return "🟡"

    return "🟢"


def status_icon(status):
    """Return an icon based on ticket status."""

    if status == "Open":
        return "🔵"

    if status == "In Progress":
        return "🟡"

    if status == "Resolved":
        return "🟢"

    return "⚪"


# ============================================================
# ASSIGNMENT HELPERS
# ============================================================

def get_assigned_team(ticket_id):
    """Safely retrieve the assigned support team."""

    try:

        assigned_team = get_ticket_assignment(ticket_id)

        if not assigned_team:
            return "Unassigned"

        return assigned_team

    except Exception:

        return "Unassigned"


def run_ticket_assignment(
    ticket_id,
    subject,
    description,
    category,
    priority,
):
    """
    Run the assignment engine safely.

    Supports assignment_engine.py functions with
    different signatures.
    """

    try:

        signature = inspect.signature(assign_ticket)

        parameter_names = list(
            signature.parameters.keys()
        )

        available_values = {
            "ticket_id": ticket_id,
            "subject": subject,
            "description": description,
            "category": category,
            "priority": priority,
        }

        kwargs = {}

        for parameter_name in parameter_names:

            if parameter_name in available_values:

                kwargs[parameter_name] = (
                    available_values[parameter_name]
                )

        # ----------------------------------------------------
        # Try keyword arguments
        # ----------------------------------------------------

        try:

            result = assign_ticket(**kwargs)

        except TypeError:

            # ------------------------------------------------
            # Fallback 1
            # ------------------------------------------------

            try:

                result = assign_ticket(
                    ticket_id,
                    subject,
                    description,
                    category,
                    priority,
                )

            except TypeError:

                # --------------------------------------------
                # Fallback 2
                # --------------------------------------------

                result = assign_ticket(
                    subject,
                    description,
                    category,
                    priority,
                )

        # ----------------------------------------------------
        # Extract result
        # ----------------------------------------------------

        if isinstance(result, dict):

            assigned_team = (
                result.get("assigned_team")
                or result.get("team")
                or result.get("assignment")
            )

            reason = (
                result.get("reason")
                or result.get("assignment_reason")
                or ""
            )

            return (
                assigned_team,
                reason,
            )

        if isinstance(result, tuple):

            if len(result) >= 2:

                return (
                    result[0],
                    result[1],
                )

            if len(result) == 1:

                return (
                    result[0],
                    "",
                )

        if result:

            return (
                result,
                "",
            )

        return (
            None,
            "",
        )

    except Exception as error:

        return (
            None,
            f"Assignment engine error: {error}",
        )


def get_assignment_reason_safe(
    ticket_id,
    subject,
    description,
    category,
    priority,
    assigned_team,
):
    """
    Safely retrieve the assignment explanation.
    """

    try:

        signature = inspect.signature(
            get_assignment_reason
        )

        parameter_names = list(
            signature.parameters.keys()
        )

        available_values = {
            "ticket_id": ticket_id,
            "subject": subject,
            "description": description,
            "category": category,
            "priority": priority,
            "assigned_team": assigned_team,
            "team": assigned_team,
        }

        kwargs = {}

        for parameter_name in parameter_names:

            if parameter_name in available_values:

                kwargs[parameter_name] = (
                    available_values[parameter_name]
                )

        try:

            reason = get_assignment_reason(
                **kwargs
            )

        except TypeError:

            try:

                reason = get_assignment_reason(
                    category,
                    priority,
                    description,
                )

            except TypeError:

                try:

                    reason = get_assignment_reason(
                        category,
                        priority,
                    )

                except TypeError:

                    reason = get_assignment_reason(
                        category,
                        assigned_team,
                    )

        if reason:

            return str(reason)

        return (
            "Ticket assigned based on "
            "category and priority."
        )

    except Exception:

        return (
            "Assignment reason is unavailable."
        )


# ============================================================
# SLA HELPER
# ============================================================

def get_ticket_sla_data(ticket_id):
    """
    Safely retrieve SLA information.

    Returns:
        response_due,
        resolution_due,
        sla_created_at
    """

    try:

        sla_data = get_ticket_sla(ticket_id)

        if not sla_data:

            return (
                None,
                None,
                None,
            )

        if len(sla_data) >= 4:

            (
                sla_ticket_id,
                response_due,
                resolution_due,
                sla_created_at,
            ) = sla_data

            return (
                response_due,
                resolution_due,
                sla_created_at,
            )

        return (
            None,
            None,
            None,
        )

    except Exception:

        return (
            None,
            None,
            None,
        )


# ============================================================
# SLA DISPLAY HELPERS
# ============================================================

def format_due_time(due_time):
    """Convert ISO datetime into a readable format."""

    if not due_time:

        return "Not available"

    try:

        if isinstance(
            due_time,
            datetime,
        ):

            parsed_time = due_time

        else:

            parsed_time = datetime.fromisoformat(
                str(due_time)
            )

        return parsed_time.strftime(
            "%d %b %Y, %I:%M %p"
        )

    except Exception:

        return str(due_time)


def get_sla_display(
    resolution_due,
    status,
):
    """
    Use sla_engine.py as the single source of truth.
    """

    try:

        return analyze_sla(
            resolution_due,
            status,
        )

    except Exception:

        return {
            "status": "SLA Not Available",
            "display": "⚪ SLA Not Available",
            "remaining": "SLA unavailable",
            "due_time": format_due_time(
                resolution_due
            ),
            "escalation_icon": "⚪",
            "escalation_level": "None",
            "escalation_message": (
                "SLA information is unavailable."
            ),
        }


# ============================================================
# ESCALATION PRIORITY
# ============================================================

def escalation_priority(sla_result):

    status = sla_result.get(
        "status",
        "SLA Not Available",
    )

    if status == "SLA Breached":

        return 1

    if status == "SLA Approaching":

        return 2

    return 3


# ============================================================
# AGENT WORKSPACE
# ============================================================

def show_agent_workspace():

    st.header(
        "🎯 Agent Workspace"
    )

    st.write(
        "Review, analyze, assign, and resolve "
        "support tickets from one workspace."
    )

    # ========================================================
    # WORKSPACE STYLING
    # ========================================================

    st.markdown(
        """
        <style>

        .workspace-ticket {
            padding: 14px;
            border-radius: 10px;
            border: 1px solid rgba(128,128,128,0.25);
            margin-bottom: 8px;
            background: rgba(128,128,128,0.06);
            width: 100%;
            box-sizing: border-box;
        }

        .ticket-title {
            font-size: 15px;
            font-weight: 650;
            margin-bottom: 6px;
            line-height: 1.4;
        }

        .ticket-meta {
            font-size: 13px;
            color: #999999;
            margin-top: 4px;
            line-height: 1.5;
        }

        .ticket-id {
            font-size: 12px;
            color: #777777;
            margin-top: 7px;
        }

        </style>
        """,
        unsafe_allow_html=True,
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
            "📭 No tickets are available yet."
        )

        return

    # ========================================================
    # WORKSPACE STATISTICS
    # ========================================================

    total_count = len(tickets)

    open_count = sum(
        1
        for ticket in tickets
        if ticket[8] == "Open"
    )

    progress_count = sum(
        1
        for ticket in tickets
        if ticket[8] == "In Progress"
    )

    resolved_count = sum(
        1
        for ticket in tickets
        if ticket[8] == "Resolved"
    )

    high_count = sum(
        1
        for ticket in tickets
        if ticket[7] == "High"
    )

    # ========================================================
    # SLA COUNTS
    # ========================================================

    sla_on_track_count = 0
    sla_approaching_count = 0
    sla_breached_count = 0

    for ticket in tickets:

        ticket_id = ticket[1]
        status = ticket[8]

        (
            response_due,
            resolution_due,
            sla_created_at,
        ) = get_ticket_sla_data(
            ticket_id
        )

        sla_result = get_sla_display(
            resolution_due,
            status,
        )

        sla_status = sla_result.get(
            "status",
            "SLA Not Available",
        )

        if sla_status == "SLA On Track":

            sla_on_track_count += 1

        elif sla_status == "SLA Approaching":

            sla_approaching_count += 1

        elif sla_status == "SLA Breached":

            sla_breached_count += 1

    # ========================================================
    # GENERAL STATISTICS
    # ========================================================

    stat1, stat2, stat3, stat4, stat5 = (
        st.columns(5)
    )

    with stat1:

        st.metric(
            "🎫 Total",
            total_count,
        )

    with stat2:

        st.metric(
            "🔵 Open",
            open_count,
        )

    with stat3:

        st.metric(
            "🟡 In Progress",
            progress_count,
        )

    with stat4:

        st.metric(
            "🟢 Resolved",
            resolved_count,
        )

    with stat5:

        st.metric(
            "🔴 High Priority",
            high_count,
        )

    # ========================================================
    # SLA SUMMARY
    # ========================================================

    st.divider()

    st.subheader(
        "⏱️ SLA Overview"
    )

    sla_stat1, sla_stat2, sla_stat3 = (
        st.columns(3)
    )

    with sla_stat1:

        st.metric(
            "🟢 SLA On Track",
            sla_on_track_count,
        )

    with sla_stat2:

        st.metric(
            "🟡 SLA Approaching",
            sla_approaching_count,
        )

    with sla_stat3:

        st.metric(
            "🔴 SLA Breached",
            sla_breached_count,
        )

    st.divider()

    # ========================================================
    # SESSION STATE
    # ========================================================

    if (
        "selected_workspace_ticket"
        not in st.session_state
    ):

        st.session_state[
            "selected_workspace_ticket"
        ] = tickets[0][0]

    # ========================================================
    # SEARCH
    # ========================================================

    search_text = st.text_input(
        "🔎 Search tickets",
        placeholder=(
            "Search by ticket ID, subject, requester, "
            "email, category, or description..."
        ),
        key="workspace_search",
    ).strip().lower()

    # ========================================================
    # FILTERS
    # ========================================================

    (
        filter_col1,
        filter_col2,
        filter_col3,
        filter_col4,
    ) = st.columns(4)

    with filter_col1:

        selected_status = st.selectbox(
            "Status",
            [
                "All",
                "Open",
                "In Progress",
                "Resolved",
            ],
            key="workspace_status_filter",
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
            key="workspace_priority_filter",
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
            key="workspace_category_filter",
        )

    with filter_col4:

        selected_team = st.selectbox(
            "Assigned Team",
            SUPPORT_TEAMS,
            key="workspace_team_filter",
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

        assigned_team = get_assigned_team(
            ticket_id
        )

        (
            response_due,
            resolution_due,
            sla_created_at,
        ) = get_ticket_sla_data(
            ticket_id
        )

        sla_result = get_sla_display(
            resolution_due,
            status,
        )

        searchable_text = (
            f"{ticket_id} "
            f"{name} "
            f"{email} "
            f"{subject} "
            f"{description} "
            f"{category} "
            f"{priority} "
            f"{status} "
            f"{assigned_team} "
            f"{sla_result.get('display', '')}"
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

        matches_team = (
            selected_team == "All Teams"
            or assigned_team == selected_team
        )

        if (
            matches_search
            and matches_status
            and matches_priority
            and matches_category
            and matches_team
        ):

            filtered_tickets.append(
                ticket
            )

    # ========================================================
    # TICKET COUNT
    # ========================================================

    st.caption(
        f"Showing {len(filtered_tickets)} "
        f"of {len(tickets)} ticket(s)"
    )

    # ========================================================
    # TEAM QUEUE SUMMARY
    # ========================================================

    team_counts = {}

    for ticket in tickets:

        ticket_id = ticket[1]

        assigned_team = get_assigned_team(
            ticket_id
        )

        if assigned_team not in team_counts:

            team_counts[assigned_team] = 0

        team_counts[assigned_team] += 1

    if team_counts:

        st.subheader(
            "👥 Team Queue"
        )

        queue_columns = st.columns(
            min(len(team_counts), 4)
        )

        for index, (
            team,
            count,
        ) in enumerate(
            team_counts.items()
        ):

            with queue_columns[
                index % len(queue_columns)
            ]:

                st.metric(
                    team,
                    count,
                )

    st.divider()

    # ========================================================
    # SLA ESCALATION QUEUE
    # ========================================================

    escalation_tickets = []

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

        (
            response_due,
            resolution_due,
            sla_created_at,
        ) = get_ticket_sla_data(
            ticket_id
        )

        sla_result = get_sla_display(
            resolution_due,
            status,
        )

        sla_status = sla_result.get(
            "status",
            "SLA Not Available",
        )

        if sla_status in [
            "SLA Breached",
            "SLA Approaching",
        ]:

            escalation_tickets.append(
                (
                    ticket,
                    sla_result,
                )
            )

    escalation_tickets.sort(
        key=lambda item: escalation_priority(
            item[1]
        )
    )

    # ========================================================
    # DISPLAY ESCALATION QUEUE
    # ========================================================

    if escalation_tickets:

        st.subheader(
            "🚨 SLA Escalation Queue"
        )

        st.caption(
            "Tickets requiring immediate attention "
            "based on their SLA status."
        )

        for ticket, sla_result in escalation_tickets:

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

            escalation_icon = sla_result.get(
                "escalation_icon",
                "⚪",
            )

            escalation_level = sla_result.get(
                "escalation_level",
                "Normal",
            )

            remaining = sla_result.get(
                "remaining",
                "SLA unavailable",
            )

            assigned_team = get_assigned_team(
                ticket_id
            )

            with st.container(
                border=True
            ):

                escalation_col1, escalation_col2 = (
                    st.columns([3, 1])
                )

                with escalation_col1:

                    st.markdown(
                        f"### {escalation_icon} "
                        f"Ticket #{ticket_id}"
                    )

                    st.write(
                        f"**{subject}**"
                    )

                    st.caption(
                        f"📁 {category}  •  "
                        f"👥 {assigned_team}  •  "
                        f"{priority_icon(priority)} {priority}"
                    )

                    st.write(
                        sla_result.get(
                            "escalation_message",
                            "SLA attention required.",
                        )
                    )

                with escalation_col2:

                    st.write(
                        "**SLA Status**"
                    )

                    st.write(
                        sla_result.get(
                            "display",
                            "⚪ SLA Not Available",
                        )
                    )

                    st.caption(
                        remaining
                    )

                    st.caption(
                        f"Escalation: "
                        f"{escalation_level}"
                    )

    else:

        st.success(
            "✅ No SLA escalations. "
            "All active tickets are currently within SLA."
        )

    st.divider()

    # ========================================================
    # NO FILTER RESULTS
    # ========================================================

    if not filtered_tickets:

        st.warning(
            "🔎 No tickets match the selected "
            "search or filters."
        )

        return

    # ========================================================
    # TWO-COLUMN WORKSPACE
    # ========================================================

    ticket_column, detail_column = st.columns(
        [1, 2],
        gap="large",
    )

    # ========================================================
    # LEFT COLUMN — TICKET LIST
    # ========================================================

    with ticket_column:

        st.subheader(
            "🎫 Tickets"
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

            assigned_team = get_assigned_team(
                ticket_id
            )

            (
                response_due,
                resolution_due,
                sla_created_at,
            ) = get_ticket_sla_data(
                ticket_id
            )

            sla_result = get_sla_display(
                resolution_due,
                status,
            )

            with st.container(
                border=True
            ):

                st.markdown(
                    f"### {p_icon} {subject}"
                )

                st.caption(
                    f"📁 {category}  •  "
                    f"{p_icon} {priority}  •  "
                    f"{s_icon} {status}"
                )

                st.caption(
                    f"👥 Assigned Team: "
                    f"{assigned_team}"
                )

                st.caption(
                    f"⏱️ "
                    f"{sla_result.get('display', '⚪ SLA Not Available')}"
                    f"  •  "
                    f"{sla_result.get('remaining', 'SLA unavailable')}"
                )

                st.caption(
                    f"🎫 Ticket #{ticket_id}"
                )

                if st.button(
                    "Open Ticket",
                    key=f"ticket_{database_id}",
                    use_container_width=True,
                ):

                    st.session_state[
                        "selected_workspace_ticket"
                    ] = database_id

                    st.rerun()

    # ========================================================
    # FIND SELECTED TICKET
    # ========================================================

    selected_ticket = None

    selected_database_id = (
        st.session_state[
            "selected_workspace_ticket"
        ]
    )

    for ticket in filtered_tickets:

        if ticket[0] == selected_database_id:

            selected_ticket = ticket

            break

    # ========================================================
    # FALLBACK
    # ========================================================

    if selected_ticket is None:

        selected_ticket = filtered_tickets[0]

        st.session_state[
            "selected_workspace_ticket"
        ] = selected_ticket[0]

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

    p_icon = priority_icon(
        priority
    )

    s_icon = status_icon(
        status
    )

    assigned_team = get_assigned_team(
        ticket_id
    )

    # ========================================================
    # SELECTED TICKET SLA
    # ========================================================

    (
        response_due,
        resolution_due,
        sla_created_at,
    ) = get_ticket_sla_data(
        ticket_id
    )

    sla_result = get_sla_display(
        resolution_due,
        status,
    )

    # ========================================================
    # RIGHT COLUMN
    # ========================================================

    with detail_column:

        # ====================================================
        # TICKET HEADER
        # ====================================================

        st.caption(
            f"🎫 Ticket #{ticket_id}"
        )

        st.markdown(
            f"# {subject}"
        )

        (
            header_col1,
            header_col2,
            header_col3,
            header_col4,
        ) = st.columns(4)

        with header_col1:

            st.write(
                f"{p_icon} **Priority:** {priority}"
            )

        with header_col2:

            st.write(
                f"{s_icon} **Status:** {status}"
            )

        with header_col3:

            st.write(
                f"📁 **Category:** {category}"
            )

        with header_col4:

            st.write(
                f"👥 **Assigned Team:** "
                f"{assigned_team}"
            )

        # ====================================================
        # AI TICKET INTELLIGENCE
        # ====================================================

        st.divider()

        st.subheader(
            "🧠 AI Ticket Intelligence"
        )

        try:

            ai_analysis = analyze_ticket(
                subject,
                description,
            )

            # ------------------------------------------------
            # AI RECOMMENDATIONS
            # ------------------------------------------------

            ai_col1, ai_col2, ai_col3 = (
                st.columns(3)
            )

            with ai_col1:

                category_result = (
                    ai_analysis["category"]
                )

                st.metric(
                    "🏷️ Predicted Category",
                    category_result["category"],
                )

                st.caption(
                    f"Confidence: "
                    f"{category_result['confidence']}%"
                )

            with ai_col2:

                priority_result = (
                    ai_analysis["priority"]
                )

                st.metric(
                    "🚦 Recommended Priority",
                    priority_result["priority"],
                )

                st.caption(
                    f"Confidence: "
                    f"{priority_result['confidence']}%"
                )

            with ai_col3:

                team_result = (
                    ai_analysis["team"]
                )

                st.metric(
                    "👥 Recommended Team",
                    team_result["team"],
                )

            # ------------------------------------------------
            # MATCHED KEYWORDS
            # ------------------------------------------------

            category_keywords = (
                ai_analysis["category"]
                .get(
                    "matched_keywords",
                    [],
                )
            )

            priority_keywords = (
                ai_analysis["priority"]
                .get(
                    "matched_keywords",
                    [],
                )
            )

            if category_keywords:

                st.caption(
                    "🏷️ Category indicators: "
                    + ", ".join(
                        category_keywords
                    )
                )

            if priority_keywords:

                st.caption(
                    "🚦 Priority indicators: "
                    + ", ".join(
                        priority_keywords
                    )
                )

            # ------------------------------------------------
            # RECOMMENDED TEAM
            # ------------------------------------------------

            st.info(
                f"👥 **Team Recommendation:** "
                f"{team_result['team']}\n\n"
                f"{team_result['reason']}"
            )

            # ------------------------------------------------
            # KNOWLEDGE BASE
            # ------------------------------------------------

            knowledge_articles = (
                ai_analysis[
                    "knowledge_articles"
                ]
            )

            if knowledge_articles:

                st.markdown(
                    "### 📚 Relevant Knowledge Articles"
                )

                for article in knowledge_articles:

                    with st.expander(
                        f"📄 {article['title']} "
                        f"— {article['relevance']}% relevant"
                    ):

                        st.caption(
                            f"Keywords: "
                            f"{article['keywords']}"
                        )

                        st.write(
                            article["solution"]
                        )

            else:

                st.info(
                    "📚 No directly matching "
                    "knowledge articles found."
                )

            # ------------------------------------------------
            # SIMILAR TICKETS
            # ------------------------------------------------

            similar_tickets = (
                ai_analysis[
                    "similar_tickets"
                ]
            )

            if similar_tickets:

                st.markdown(
                    "### 🔎 Similar Historical Tickets"
                )

                for similar in similar_tickets:

                    with st.container(
                        border=True
                    ):

                        st.write(
                            f"🎫 **#{similar['ticket_id']}** — "
                            f"{similar['subject']}"
                        )

                        st.caption(
                            f"Similarity: "
                            f"{similar['similarity']}% • "
                            f"Category: "
                            f"{similar['category']} • "
                            f"Priority: "
                            f"{similar['priority']} • "
                            f"Status: "
                            f"{similar['status']}"
                        )

                        if similar[
                            "resolution_notes"
                        ]:

                            st.success(
                                "Previous Resolution:"
                            )

                            st.write(
                                similar[
                                    "resolution_notes"
                                ]
                            )

            else:

                st.info(
                    "🔎 No similar historical "
                    "tickets found."
                )

            # ------------------------------------------------
            # SUGGESTED RESOLUTION
            # ------------------------------------------------

            resolution = (
                ai_analysis[
                    "resolution"
                ]
            )

            st.markdown(
                "### 💡 Suggested Resolution"
            )

            if resolution[
                "source"
            ] == "Knowledge Base":

                st.success(
                    f"📚 Based on knowledge article: "
                    f"**{resolution['article']}**"
                )

            else:

                st.info(
                    "🤖 Generated from SupportIQ "
                    "ticket intelligence."
                )

            st.write(
                resolution["suggestion"]
            )

        except Exception as error:

            st.warning(
                f"🧠 AI analysis unavailable: "
                f"{error}"
            )

        # ====================================================
        # ASSIGNMENT
        # ====================================================

        st.divider()

        st.subheader(
            "👥 Ticket Assignment"
        )

        assignment_col1, assignment_col2 = (
            st.columns([2, 1])
        )

        with assignment_col1:

            if assigned_team == "Unassigned":

                st.warning(
                    "⚠️ This ticket is currently "
                    "unassigned."
                )

            else:

                st.success(
                    f"Assigned to: **{assigned_team}**"
                )

        with assignment_col2:

            if st.button(
                "🤖 Auto Assign Ticket",
                key=f"auto_assign_{database_id}",
                use_container_width=True,
            ):

                with st.spinner(
                    "Analyzing ticket and assigning team..."
                ):

                    (
                        new_team,
                        assignment_result_reason,
                    ) = run_ticket_assignment(
                        ticket_id,
                        subject,
                        description,
                        category,
                        priority,
                    )

                if new_team:

                    new_team = str(
                        new_team
                    )

                    try:

                        save_ticket_assignment(
                            ticket_id,
                            new_team,
                        )

                    except Exception as error:

                        st.error(
                            f"❌ Assignment was generated "
                            f"but could not be saved: "
                            f"{error}"
                        )

                        return

                    st.session_state[
                        f"assignment_team_{database_id}"
                    ] = new_team

                    if assignment_result_reason:

                        st.session_state[
                            f"assignment_reason_{database_id}"
                        ] = str(
                            assignment_result_reason
                        )

                    else:

                        st.session_state[
                            f"assignment_reason_{database_id}"
                        ] = (
                            get_assignment_reason_safe(
                                ticket_id,
                                subject,
                                description,
                                category,
                                priority,
                                new_team,
                            )
                        )

                    st.success(
                        f"✅ Ticket assigned to "
                        f"{new_team}"
                    )

                    st.rerun()

                else:

                    st.error(
                        "❌ The assignment engine "
                        "could not assign this ticket."
                    )

        # ====================================================
        # ASSIGNMENT REASON
        # ====================================================

        current_assignment_reason = (
            st.session_state.get(
                f"assignment_reason_{database_id}"
            )
        )

        if not current_assignment_reason:

            current_assignment_reason = (
                get_assignment_reason_safe(
                    ticket_id,
                    subject,
                    description,
                    category,
                    priority,
                    assigned_team,
                )
            )

        st.info(
            f"🧠 **Assignment Reason:** "
            f"{current_assignment_reason}"
        )

        # ====================================================
        # MANUAL REASSIGNMENT
        # ====================================================

        with st.expander(
            "🔄 Reassign Ticket"
        ):

            reassignment_options = [
                team
                for team in SUPPORT_TEAMS
                if team != "All Teams"
            ]

            current_team_index = (
                reassignment_options.index(
                    assigned_team
                )
                if assigned_team in reassignment_options
                else 0
            )

            new_assigned_team = st.selectbox(
                "Support Team",
                reassignment_options,
                index=current_team_index,
                key=f"reassign_team_{database_id}",
            )

            if st.button(
                "💾 Save Assignment",
                use_container_width=True,
                key=f"save_assignment_{database_id}",
            ):

                try:

                    save_ticket_assignment(
                        ticket_id,
                        new_assigned_team,
                    )

                    st.session_state[
                        f"assignment_reason_{database_id}"
                    ] = (
                        f"Ticket was manually assigned "
                        f"to {new_assigned_team}."
                    )

                    st.success(
                        f"✅ Ticket assigned to "
                        f"{new_assigned_team}."
                    )

                    st.rerun()

                except Exception as error:

                    st.error(
                        f"❌ Could not update assignment: "
                        f"{error}"
                    )

        # ====================================================
        # SLA INFORMATION
        # ====================================================

        st.divider()

        st.subheader(
            "⏱️ SLA Information"
        )

        sla_col1, sla_col2, sla_col3 = (
            st.columns(3)
        )

        with sla_col1:

            st.write(
                "**SLA Status**"
            )

            st.write(
                sla_result.get(
                    "display",
                    "⚪ SLA Not Available",
                )
            )

            st.caption(
                sla_result.get(
                    "remaining",
                    "SLA unavailable",
                )
            )

        with sla_col2:

            st.write(
                "**Response Due**"
            )

            st.write(
                format_due_time(
                    response_due
                )
            )

        with sla_col3:

            st.write(
                "**Resolution Due**"
            )

            st.write(
                format_due_time(
                    resolution_due
                )
            )

        st.info(
            sla_result.get(
                "escalation_message",
                "SLA information is unavailable.",
            )
        )

        # ====================================================
        # CUSTOMER INFORMATION
        # ====================================================

        st.divider()

        st.subheader(
            "👤 Customer Information"
        )

        customer_col1, customer_col2 = (
            st.columns(2)
        )

        with customer_col1:

            st.write(
                f"**Name:** {name}"
            )

        with customer_col2:

            st.write(
                f"**Email:** {email}"
            )

        # ====================================================
        # CUSTOMER ISSUE
        # ====================================================

        st.divider()

        st.subheader(
            "📋 Customer Issue"
        )

        st.info(
            description
        )

        # ====================================================
        # KNOWLEDGE BASE
        # ====================================================

        st.divider()

        st.subheader(
            "💡 Knowledge Base Recommendation"
        )

        try:

            (
                article_title,
                recommendation,
                match_score,
            ) = get_recommendation(
                subject,
                description,
            )

            st.write(
                f"**Article:** {article_title}"
            )

            st.caption(
                f"Keyword match score: "
                f"{match_score}"
            )

            st.info(
                recommendation
            )

        except Exception as error:

            article_title = "No article available"
            recommendation = (
                "Knowledge base recommendation "
                "is currently unavailable."
            )

            st.warning(
                f"⚠️ Could not load knowledge base "
                f"recommendation: {error}"
            )

        # ====================================================
        # AI RESOLUTION GUIDANCE
        # ====================================================

        st.divider()

        st.subheader(
            "🤖 AI Resolution Guidance"
        )

        resolution_key = (
            f"resolution_result_{database_id}"
        )

        if st.button(
            "🤖 Generate Resolution Guidance",
            key=f"resolution_{database_id}",
            use_container_width=True,
        ):

            with st.spinner(
                "AI is preparing resolution guidance..."
            ):

                try:

                    ai_resolution = (
                        generate_ai_resolution(
                            subject,
                            description,
                            article_title,
                            recommendation,
                        )
                    )

                    st.session_state[
                        resolution_key
                    ] = ai_resolution

                except Exception as error:

                    st.error(
                        f"❌ Could not generate "
                        f"resolution guidance: "
                        f"{error}"
                    )

        if resolution_key in st.session_state:

            st.markdown(
                st.session_state[
                    resolution_key
                ]
            )

        else:

            st.caption(
                "Generate AI guidance to help "
                "resolve this ticket."
            )

        # ====================================================
        # AI CUSTOMER RESPONSE
        # ====================================================

        st.divider()

        st.subheader(
            "✉️ AI Customer Response"
        )

        response_key = (
            f"customer_response_result_{database_id}"
        )

        if st.button(
            "✉️ Generate Customer Response",
            key=f"customer_response_{database_id}",
            use_container_width=True,
        ):

            resolution_text = (
                st.session_state.get(
                    resolution_key,
                    recommendation,
                )
            )

            with st.spinner(
                "AI is writing the customer response..."
            ):

                try:

                    customer_response = (
                        generate_customer_response(
                            name,
                            subject,
                            description,
                            resolution_text,
                        )
                    )

                    st.session_state[
                        response_key
                    ] = customer_response

                except Exception as error:

                    st.error(
                        f"❌ Could not generate "
                        f"customer response: "
                        f"{error}"
                    )

        if response_key in st.session_state:

            st.text_area(
                "Customer Response",
                value=st.session_state[
                    response_key
                ],
                height=220,
                key=f"response_display_{database_id}",
            )

            st.caption(
                "⚠️ Review the AI-generated response "
                "before sending it to the customer."
            )

        else:

            st.caption(
                "Generate an AI response that "
                "can be sent to the customer."
            )

        # ====================================================
        # TICKET RESOLUTION
        # ====================================================

        st.divider()

        st.subheader(
            "📝 Ticket Resolution"
        )

        status_options = [
            "Open",
            "In Progress",
            "Resolved",
        ]

        current_status_index = (
            status_options.index(status)
            if status in status_options
            else 0
        )

        new_status = st.selectbox(
            "Ticket Status",
            status_options,
            index=current_status_index,
            key=f"workspace_status_{database_id}",
        )

        agent_notes = st.text_area(
            "Agent Resolution Notes",
            value=resolution_notes or "",
            placeholder=(
                "Example: Asked the customer to "
                "reconnect to the company Wi-Fi "
                "and restart the network adapter."
            ),
            height=150,
            key=f"workspace_notes_{database_id}",
        )

        if st.button(
            "💾 Save Ticket Update",
            use_container_width=True,
            key=f"workspace_save_{database_id}",
        ):

            try:

                update_ticket(
                    database_id,
                    new_status,
                    agent_notes,
                )

                # --------------------------------------------
                # Clear stale AI results
                # --------------------------------------------

                st.session_state.pop(
                    f"resolution_result_{database_id}",
                    None,
                )

                st.session_state.pop(
                    f"customer_response_result_{database_id}",
                    None,
                )

                st.success(
                    "✅ Ticket updated successfully."
                )

                # --------------------------------------------
                # Refresh workspace
                # --------------------------------------------

                st.rerun()

            except Exception as error:

                st.error(
                    f"❌ Could not update ticket: "
                    f"{error}"
                )

        # ====================================================
        # TICKET ACTIVITY HISTORY
        # ====================================================

        st.divider()

        st.subheader(
            "📜 Ticket Activity History"
        )

        try:

            ticket_history = get_ticket_history(
                ticket_id
            )

        except Exception as error:

            ticket_history = []

            st.error(
                f"❌ Could not load ticket history: "
                f"{error}"
            )

        if ticket_history:

            for (
                action,
                details,
                created_at,
            ) in ticket_history:

                # --------------------------------------------
                # Activity icon
                # --------------------------------------------

                if action == "Ticket Created":

                    activity_icon = "🎫"

                elif action == "Ticket Assigned":

                    activity_icon = "👥"

                elif action == "Ticket Reassigned":

                    activity_icon = "🔄"

                elif action == "SLA Created":

                    activity_icon = "⏱️"

                elif action == "Status Changed":

                    activity_icon = "🔄"

                elif action == "Resolution Notes Updated":

                    activity_icon = "📝"

                else:

                    activity_icon = "📌"

                # --------------------------------------------
                # Format timestamp
                # --------------------------------------------

                try:

                    formatted_time = (
                        datetime.fromisoformat(
                            str(created_at)
                        ).strftime(
                            "%d %b %Y, %I:%M %p"
                        )
                    )

                except Exception:

                    formatted_time = str(
                        created_at
                    )

                # --------------------------------------------
                # Display activity
                # --------------------------------------------

                with st.container(
                    border=True
                ):

                    st.markdown(
                        f"### {activity_icon} {action}"
                    )

                    st.caption(
                        f"🕒 {formatted_time}"
                    )

                    if details:

                        st.write(
                            details
                        )

        else:

            st.info(
                "📭 No activity has been recorded "
                "for this ticket yet."
            )