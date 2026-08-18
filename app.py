import streamlit as st

from database import (
    initialize_database,
)

from auth import (
    initialize_authentication,
    authenticate_user,
    create_user,
    login_user,
    logout_user,
    is_logged_in,
    get_current_user,
    get_current_user_role,
)

from dashboard import (
    show_dashboard,
)

from admin_dashboard import (
    show_admin_dashboard,
    show_analytics_dashboard,
    show_ticket_management,
)

from agent_workspace import (
    show_agent_workspace,
)

from customer_dashboard import (
    show_customer_dashboard,
)

import ticket_intake

from customer_portal import (
    show_customer_portal,
)


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="SupportIQ",
    page_icon="🛠️",
    layout="wide",
)


# ============================================================
# DATABASE INITIALIZATION
# ============================================================

initialize_database()


# ============================================================
# AUTHENTICATION INITIALIZATION
# ============================================================

initialize_authentication()


# ============================================================
# LOGIN / REGISTER PAGE
# ============================================================

def show_authentication_page():

    st.title("🛠️ SupportIQ")

    st.subheader(
        "AI Support Ticket Intelligence Platform"
    )

    st.write(
        "Sign in to access your SupportIQ workspace."
    )

    st.divider()

    login_tab, register_tab = st.tabs(
        [
            "🔐 Login",
            "📝 Register",
        ]
    )

    # ========================================================
    # LOGIN
    # ========================================================

    with login_tab:

        st.subheader(
            "🔐 Sign in"
        )

        login_email = st.text_input(
            "Email",
            placeholder="you@example.com",
            key="login_email",
        )

        login_password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password",
            key="login_password",
        )

        if st.button(
            "🔐 Login",
            use_container_width=True,
            key="login_button",
        ):

            if not login_email.strip():

                st.error(
                    "❌ Please enter your email address."
                )

            elif not login_password:

                st.error(
                    "❌ Please enter your password."
                )

            else:

                user = authenticate_user(
                    login_email,
                    login_password,
                )

                if user:

                    login_user(
                        user
                    )

                    st.success(
                        "✅ Login successful."
                    )

                    st.rerun()

                else:

                    st.error(
                        "❌ Invalid email or password."
                    )

    # ========================================================
    # REGISTER
    # ========================================================

    with register_tab:

        st.subheader(
            "📝 Create Customer Account"
        )

        register_name = st.text_input(
            "Full Name",
            placeholder="John Smith",
            key="register_name",
        )

        register_email = st.text_input(
            "Email",
            placeholder="john@example.com",
            key="register_email",
        )

        register_password = st.text_input(
            "Password",
            type="password",
            placeholder="Minimum 8 characters",
            key="register_password",
        )

        register_confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            placeholder="Re-enter your password",
            key="register_confirm_password",
        )

        if st.button(
            "📝 Create Account",
            use_container_width=True,
            key="register_button",
        ):

            if not register_name.strip():

                st.error(
                    "❌ Name is required."
                )

            elif not register_email.strip():

                st.error(
                    "❌ Email is required."
                )

            elif not register_password:

                st.error(
                    "❌ Password is required."
                )

            elif len(register_password) < 8:

                st.error(
                    "❌ Password must contain "
                    "at least 8 characters."
                )

            elif (
                register_password
                != register_confirm_password
            ):

                st.error(
                    "❌ Passwords do not match."
                )

            else:

                try:

                    create_user(
                        name=register_name,
                        email=register_email,
                        password=register_password,
                        role="Customer",
                    )

                    st.success(
                        "✅ Account created successfully. "
                        "You can now log in."
                    )

                except ValueError as error:

                    st.error(
                        f"❌ {error}"
                    )

                except Exception as error:

                    st.error(
                        f"❌ Could not create account: "
                        f"{error}"
                    )


# ============================================================
# AUTHENTICATION GATE
# ============================================================

if not is_logged_in():

    show_authentication_page()

    st.stop()


# ============================================================
# CURRENT USER
# ============================================================

current_user = get_current_user()

current_user_role = get_current_user_role()


# ============================================================
# VALIDATE CURRENT USER
# ============================================================

if not current_user:

    st.error(
        "❌ Unable to retrieve the current user."
    )

    logout_user()

    st.rerun()


# ============================================================
# ROLE-BASED NAVIGATION OPTIONS
# ============================================================

if current_user_role == "Customer":

    navigation_options = [
        "Customer Dashboard",
        "Create Ticket",
        "Customer Portal",
    ]

elif current_user_role == "Agent":

    navigation_options = [
        "Dashboard",
        "Create Ticket",
        "Agent Workspace",
        "Customer Portal",
    ]

elif current_user_role == "Admin":

    navigation_options = [
        "Dashboard",
        "Create Ticket",
        "Agent Workspace",
        "Admin Dashboard",
        "Ticket Management",
        "Analytics",
        "Customer Portal",
    ]

else:

    st.error(
        "❌ Invalid user role."
    )

    logout_user()

    st.rerun()


# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.title(
    "🛠️ SupportIQ"
)

st.sidebar.write(
    f"👤 **{current_user['name']}**"
)

st.sidebar.caption(
    f"{current_user['email']}"
)

st.sidebar.caption(
    f"Role: **{current_user_role}**"
)

st.sidebar.divider()


# ============================================================
# NAVIGATION
# ============================================================

page = st.sidebar.selectbox(
    "Navigation",
    navigation_options,
    key="main_navigation",
)


# ============================================================
# LOGOUT
# ============================================================

st.sidebar.divider()

if st.sidebar.button(
    "🚪 Logout",
    use_container_width=True,
    key="logout_button",
):

    logout_user()

    st.rerun()


# ============================================================
# APPLICATION HEADER
# ============================================================

st.title(
    "🛠️ SupportIQ"
)

st.write(
    "AI Support Ticket Intelligence Platform"
)


# ============================================================
# PAGE ROUTING
# ============================================================

# ============================================================
# DASHBOARD
# ============================================================

if page == "Dashboard":

    show_dashboard()


# ============================================================
# CREATE TICKET
# ============================================================

elif page == "Create Ticket":

    ticket_intake.show_ticket_intake()


# ============================================================
# CUSTOMER DASHBOARD
# ============================================================

elif page == "Customer Dashboard":

    show_customer_dashboard()


# ============================================================
# AGENT WORKSPACE
# ============================================================

elif page == "Agent Workspace":

    show_agent_workspace()


# ============================================================
# ADMIN DASHBOARD
# ============================================================

elif page == "Admin Dashboard":

    show_admin_dashboard()


# ============================================================
# TICKET MANAGEMENT
# ============================================================

elif page == "Ticket Management":

    show_ticket_management()


# ============================================================
# ANALYTICS
# ============================================================

elif page == "Analytics":

    show_analytics_dashboard()


# ============================================================
# CUSTOMER PORTAL
# ============================================================

elif page == "Customer Portal":

    show_customer_portal()


# ============================================================
# FALLBACK
# ============================================================

else:

    st.error(
        "❌ Invalid navigation option."
    )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "🛠️ SupportIQ | "
    "AI Support Ticket Intelligence Platform"
)