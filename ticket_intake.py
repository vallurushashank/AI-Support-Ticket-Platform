import streamlit as st
import uuid

from database import (
    save_ticket,
    create_table,
    create_assignment_table,
    create_sla_table,
)

from auth import (
    get_current_user,
    get_current_user_email,
    is_customer,
)

from notifications import (
    create_notification,
)

from ai_engine import (
    analyze_ticket,
)


# ============================================================
# INITIALIZE DATABASE
# ============================================================

def initialize_database():

    create_table()
    create_assignment_table()
    create_sla_table()


# ============================================================
# GENERATE TICKET ID
# ============================================================

def generate_ticket_id():

    unique_id = uuid.uuid4().hex[:8].upper()

    return f"INC-{unique_id}"


# ============================================================
# TICKET INTAKE
# ============================================================

def show_ticket_intake():

    initialize_database()

    # ========================================================
    # CURRENT USER
    # ========================================================

    user = get_current_user()

    if not user:

        st.error(
            "❌ You must be logged in to create a support ticket."
        )

        return

    current_user_email = get_current_user_email()

    current_user_name = user.get(
        "name",
        "",
    )

    # ========================================================
    # VERIFY CUSTOMER EMAIL
    # ========================================================

    if is_customer() and not current_user_email:

        st.error(
            "❌ Your account email could not be found."
        )

        return

    # ========================================================
    # HEADER
    # ========================================================

    st.header("🎫 Create Support Ticket")

    st.write(
        "Submit a support request. SupportIQ will "
        "automatically analyze the ticket, assign it to "
        "the appropriate support team, and create an SLA."
    )

    st.divider()

    # ========================================================
    # CUSTOMER INFORMATION
    # ========================================================

    st.subheader("👤 Customer Information")

    # ========================================================
    # LOGGED-IN CUSTOMER
    # ========================================================

    if is_customer():

        st.info(
            "Your customer information is automatically "
            "taken from your SupportIQ account."
        )

        customer_col1, customer_col2 = st.columns(2)

        with customer_col1:

            st.text_input(
                "Customer Name",
                value=current_user_name,
                disabled=True,
                key="ticket_customer_name",
            )

        with customer_col2:

            st.text_input(
                "Email Address",
                value=current_user_email,
                disabled=True,
                key="ticket_customer_email",
            )

        # Use authenticated account information
        name = current_user_name
        email = current_user_email

    # ========================================================
    # AGENT / ADMIN
    # ========================================================

    else:

        customer_col1, customer_col2 = st.columns(2)

        with customer_col1:

            name = st.text_input(
                "Customer Name",
                placeholder="Enter customer name",
                key="ticket_customer_name",
            )

        with customer_col2:

            email = st.text_input(
                "Email Address",
                placeholder="customer@company.com",
                key="ticket_customer_email",
            )

    # ========================================================
    # TICKET INFORMATION
    # ========================================================

    st.divider()

    st.subheader("📋 Issue Information")

    subject = st.text_input(
        "Issue Subject",
        placeholder=(
            "Example: Unable to connect to company Wi-Fi"
        ),
        key="ticket_subject",
    )

    description = st.text_area(
        "Issue Description",
        placeholder=(
            "Describe the problem in detail..."
        ),
        height=180,
        key="ticket_description",
    )

    # ========================================================
    # CATEGORY / PRIORITY
    # ========================================================

    category_col, priority_col = st.columns(2)

    with category_col:

        category = st.selectbox(
            "Category",
            [
                "Hardware",
                "Software",
                "Network",
                "Access",
                "Security",
                "Other",
            ],
            key="ticket_category",
        )

    with priority_col:

        priority = st.selectbox(
            "Priority",
            [
                "High",
                "Medium",
                "Low",
            ],
            key="ticket_priority",
        )

    # ========================================================
    # SUBMIT
    # ========================================================

    st.divider()

    submit_ticket = st.button(
        "🚀 Create Support Ticket",
        type="primary",
        use_container_width=True,
    )

    if not submit_ticket:

        return

    # ========================================================
    # VALIDATION
    # ========================================================

    if not name or not name.strip():

        st.error(
            "❌ Customer name is required."
        )

        return

    if not email or not email.strip():

        st.error(
            "❌ Customer email is required."
        )

        return

    if not subject or not subject.strip():

        st.error(
            "❌ Please enter an issue subject."
        )

        return

    if not description or not description.strip():

        st.error(
            "❌ Please describe the issue."
        )

        return

    # ========================================================
    # NORMALIZE DATA
    # ========================================================

    name = name.strip()

    email = email.strip().lower()

    subject = subject.strip()

    description = description.strip()

    # ========================================================
    # CUSTOMER SECURITY CHECK
    # ========================================================

    if is_customer():

        authenticated_email = (
            current_user_email.strip().lower()
            if current_user_email
            else ""
        )

        if email != authenticated_email:

            st.error(
                "❌ Customer account information could not "
                "be verified. Please log in again."
            )

            return

    # ========================================================
    # AI TICKET ANALYSIS
    # ========================================================

    ai_analysis = None

    try:

        with st.spinner(
            "🤖 SupportIQ AI is analyzing your ticket..."
        ):

            ai_analysis = analyze_ticket(
                subject,
                description,
            )

    except Exception as ai_error:

        ai_analysis = None

        st.warning(
            "⚠️ AI analysis could not be completed. "
            "The ticket will still be created normally."
        )

    # ========================================================
    # DISPLAY AI RECOMMENDATION
    # ========================================================

    if ai_analysis:

        ai_category = ai_analysis.get(
            "category",
            {},
        )

        ai_priority = ai_analysis.get(
            "priority",
            {},
        )

        ai_team = ai_analysis.get(
            "team",
            {},
        )

        st.subheader(
            "🤖 SupportIQ AI Analysis"
        )

        ai_col1, ai_col2, ai_col3 = st.columns(3)

        # ----------------------------------------------------
        # AI CATEGORY
        # ----------------------------------------------------

        with ai_col1:

            st.metric(
                "Recommended Category",
                ai_category.get(
                    "category",
                    "Other",
                ),
            )

            st.caption(
                f"Confidence: "
                f"{ai_category.get('confidence', 0)}%"
            )

        # ----------------------------------------------------
        # AI PRIORITY
        # ----------------------------------------------------

        with ai_col2:

            st.metric(
                "Recommended Priority",
                ai_priority.get(
                    "priority",
                    "Low",
                ),
            )

            st.caption(
                f"Confidence: "
                f"{ai_priority.get('confidence', 0)}%"
            )

        # ----------------------------------------------------
        # AI TEAM
        # ----------------------------------------------------

        with ai_col3:

            st.metric(
                "Recommended Team",
                ai_team.get(
                    "team",
                    "Service Desk",
                ),
            )

        # ----------------------------------------------------
        # MATCHED KEYWORDS
        # ----------------------------------------------------

        if ai_category.get(
            "matched_keywords"
        ):

            st.write(
                "**Matched category keywords:** "
                + ", ".join(
                    ai_category[
                        "matched_keywords"
                    ]
                )
            )

        # ----------------------------------------------------
        # SIMILAR TICKETS
        # ----------------------------------------------------

        similar_tickets = ai_analysis.get(
            "similar_tickets",
            [],
        )

        if similar_tickets:

            st.write(
                f"🔎 Found "
                f"{len(similar_tickets)} "
                f"similar historical ticket(s)."
            )

        # ----------------------------------------------------
        # KNOWLEDGE ARTICLES
        # ----------------------------------------------------

        knowledge_articles = ai_analysis.get(
            "knowledge_articles",
            [],
        )

        if knowledge_articles:

            st.write(
                f"📚 Found "
                f"{len(knowledge_articles)} "
                f"relevant knowledge-base article(s)."
            )

        # ----------------------------------------------------
        # SUGGESTED RESOLUTION
        # ----------------------------------------------------

        resolution = ai_analysis.get(
            "resolution"
        )

        if resolution:

            with st.expander(
                "💡 Suggested Resolution"
            ):

                st.write(
                    resolution.get(
                        "suggestion",
                        "No suggestion available.",
                    )
                )

                st.caption(
                    f"Source: "
                    f"{resolution.get('source', 'AI')}"
                )

    # ========================================================
    # CREATE TICKET ID
    # ========================================================

    ticket_id = generate_ticket_id()

    # ========================================================
    # CREATE TICKET OBJECT
    # ========================================================

    ticket = {

        "ticket_id": ticket_id,

        "name": name,

        "email": email,

        "subject": subject,

        "description": description,

        "category": category,

        "priority": priority,

        "status": "Open",

    }

    # ========================================================
    # SAVE TICKET
    # ========================================================

    try:

        with st.spinner(
            "Creating ticket and running automation..."
        ):

            save_ticket(ticket)

    except Exception as error:

        st.error(
            f"❌ Could not create ticket: {error}"
        )

        return

    # ========================================================
    # CREATE CUSTOMER NOTIFICATION
    # ========================================================

    try:

        create_notification(
            recipient_email=email,
            notification_type="ticket_created",
            title="🎫 Ticket Created",
            message=(
                f"Your support ticket {ticket_id} "
                f"has been created successfully."
            ),
            ticket_id=ticket_id,
        )

    except Exception as notification_error:

        # Notification failure should NOT
        # cause ticket creation to fail.

        st.warning(
            "⚠️ Ticket was created successfully, "
            "but the customer notification could not "
            f"be created: {notification_error}"
        )

    # ========================================================
    # SUCCESS MESSAGE
    # ========================================================

    st.success(
        f"✅ Ticket **{ticket_id}** created successfully."
    )

    st.info(
        "🤖 SupportIQ automatically analyzed the ticket, "
        "assigned it, and created its SLA."
    )

    # ========================================================
    # SHOW CREATED TICKET
    # ========================================================

    st.divider()

    st.subheader(
        "🎫 Ticket Created"
    )

    result_col1, result_col2 = st.columns(2)

    with result_col1:

        st.write(
            f"**Ticket ID:** {ticket_id}"
        )

        st.write(
            f"**Category:** {category}"
        )

        st.write(
            f"**Priority:** {priority}"
        )

    with result_col2:

        st.write(
            "**Status:** 🟢 Open"
        )

        st.write(
            "👥 **Assignment:** Automatic"
        )

        st.write(
            "⏱️ **SLA:** Automatically created"
        )

    # ========================================================
    # SHOW AI RECOMMENDATION IN CREATED TICKET
    # ========================================================

    if ai_analysis:

        ai_category_name = ai_analysis.get(
            "category",
            {},
        ).get(
            "category",
            "Other",
        )

        ai_priority_name = ai_analysis.get(
            "priority",
            {},
        ).get(
            "priority",
            "Low",
        )

        ai_team_name = ai_analysis.get(
            "team",
            {},
        ).get(
            "team",
            "Service Desk",
        )

        st.divider()

        st.subheader(
            "🤖 AI Recommendations Used"
        )

        recommendation_col1, recommendation_col2, recommendation_col3 = (
            st.columns(3)
        )

        with recommendation_col1:

            st.write(
                f"**Category:** {ai_category_name}"
            )

        with recommendation_col2:

            st.write(
                f"**Priority:** {ai_priority_name}"
            )

        with recommendation_col3:

            st.write(
                f"**Team:** {ai_team_name}"
            )