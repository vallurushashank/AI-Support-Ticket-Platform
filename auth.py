import sqlite3
import hashlib
import secrets
import streamlit as st

from database import get_connection


# ============================================================
# AUTHENTICATION CONFIGURATION
# ============================================================

SESSION_USER_KEY = "supportiq_user"
SESSION_LOGGED_IN_KEY = "supportiq_logged_in"


# ============================================================
# PASSWORD HASHING
# ============================================================

def hash_password(password):
    """
    Securely hash a password using PBKDF2-HMAC-SHA256.

    A unique random salt is generated for every password.
    """

    if not password:
        raise ValueError(
            "Password cannot be empty."
        )

    salt = secrets.token_bytes(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        100_000,
    )

    return (
        salt.hex()
        + ":"
        + password_hash.hex()
    )


# ============================================================
# PASSWORD VERIFICATION
# ============================================================

def verify_password(
    password,
    stored_password,
):
    """
    Verify a password against its stored hash.
    """

    try:

        salt_hex, stored_hash_hex = (
            stored_password.split(":")
        )

        salt = bytes.fromhex(
            salt_hex
        )

        stored_hash = bytes.fromhex(
            stored_hash_hex
        )

        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            100_000,
        )

        return secrets.compare_digest(
            password_hash,
            stored_hash,
        )

    except Exception:

        return False


# ============================================================
# AUTHENTICATION TABLE
# ============================================================

def create_users_table():
    """
    Create the SupportIQ users table.
    """

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'Customer',
            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    connection.commit()
    connection.close()


# ============================================================
# CREATE USER
# ============================================================

def create_user(
    name,
    email,
    password,
    role="Customer",
):
    """
    Create a new SupportIQ user.
    """

    name = name.strip()
    email = email.strip().lower()

    if not name:

        raise ValueError(
            "Name is required."
        )

    if not email:

        raise ValueError(
            "Email is required."
        )

    if not password:

        raise ValueError(
            "Password is required."
        )

    if len(password) < 8:

        raise ValueError(
            "Password must contain at least 8 characters."
        )

    allowed_roles = {
        "Customer",
        "Agent",
        "Admin",
    }

    if role not in allowed_roles:

        raise ValueError(
            "Invalid user role."
        )

    password_hash = hash_password(
        password
    )

    connection = get_connection()
    cursor = connection.cursor()

    try:

        cursor.execute(
            """
            INSERT INTO users (
                name,
                email,
                password_hash,
                role
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                name,
                email,
                password_hash,
                role,
            ),
        )

        connection.commit()

    except sqlite3.IntegrityError:

        connection.close()

        raise ValueError(
            "An account with this email already exists."
        )

    except Exception:

        connection.rollback()
        connection.close()

        raise

    connection.close()

    return True


# ============================================================
# GET USER BY EMAIL
# ============================================================

def get_user_by_email(email):
    """
    Retrieve a user using their email address.
    """

    email = email.strip().lower()

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            id,
            name,
            email,
            password_hash,
            role,
            created_at
        FROM users
        WHERE email = ?
        """,
        (
            email,
        ),
    )

    user = cursor.fetchone()

    connection.close()

    return user


# ============================================================
# GET USER BY ID
# ============================================================

def get_user_by_id(user_id):
    """
    Retrieve a user using their database ID.
    """

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            id,
            name,
            email,
            password_hash,
            role,
            created_at
        FROM users
        WHERE id = ?
        """,
        (
            user_id,
        ),
    )

    user = cursor.fetchone()

    connection.close()

    return user


# ============================================================
# LOGIN
# ============================================================

def authenticate_user(
    email,
    password,
):
    """
    Authenticate a user.

    Returns the user record if authentication
    succeeds, otherwise returns None.
    """

    email = email.strip().lower()

    if not email or not password:

        return None

    user = get_user_by_email(
        email
    )

    if not user:

        return None

    stored_password_hash = user[3]

    if not verify_password(
        password,
        stored_password_hash,
    ):

        return None

    return user


# ============================================================
# LOGIN SESSION
# ============================================================

def login_user(user):
    """
    Store authenticated user information
    inside the Streamlit session.
    """

    st.session_state[
        SESSION_LOGGED_IN_KEY
    ] = True

    st.session_state[
        SESSION_USER_KEY
    ] = {
        "id": user[0],
        "name": user[1],
        "email": user[2],
        "role": user[4],
    }


# ============================================================
# LOGOUT
# ============================================================

def logout_user():
    """
    Clear the current authentication session.
    """

    st.session_state.pop(
        SESSION_LOGGED_IN_KEY,
        None,
    )

    st.session_state.pop(
        SESSION_USER_KEY,
        None,
    )


# ============================================================
# CHECK LOGIN
# ============================================================

def is_logged_in():
    """
    Return True if a user is currently authenticated.
    """

    return st.session_state.get(
        SESSION_LOGGED_IN_KEY,
        False,
    )


# ============================================================
# CURRENT USER
# ============================================================

def get_current_user():
    """
    Return the currently authenticated user.

    Returns None when nobody is logged in.
    """

    if not is_logged_in():

        return None

    return st.session_state.get(
        SESSION_USER_KEY
    )


# ============================================================
# CURRENT USER ROLE
# ============================================================

def get_current_user_role():
    """
    Return the current user's role.
    """

    user = get_current_user()

    if not user:

        return None

    return user.get(
        "role"
    )


# ============================================================
# CURRENT USER EMAIL
# ============================================================

def get_current_user_email():
    """
    Return the current user's email.
    """

    user = get_current_user()

    if not user:

        return None

    return user.get(
        "email"
    )


# ============================================================
# ROLE CHECK
# ============================================================

def has_role(role):
    """
    Check whether the current user has
    the specified role.
    """

    current_role = (
        get_current_user_role()
    )

    return current_role == role


# ============================================================
# ADMIN CHECK
# ============================================================

def is_admin():
    """
    Return True when the current user is an Admin.
    """

    return has_role(
        "Admin"
    )


# ============================================================
# AGENT CHECK
# ============================================================

def is_agent():
    """
    Return True when the current user is an Agent.
    """

    return has_role(
        "Agent"
    )


# ============================================================
# CUSTOMER CHECK
# ============================================================

def is_customer():
    """
    Return True when the current user is a Customer.
    """

    return has_role(
        "Customer"
    )


# ============================================================
# CREATE DEFAULT ADMIN
# ============================================================

def create_default_admin():
    """
    Create a default administrator account if
    no administrator currently exists.

    Default credentials:

        Email:
            admin@supportiq.com

        Password:
            Admin@123
    """

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT id
        FROM users
        WHERE role = 'Admin'
        LIMIT 1
        """
    )

    existing_admin = cursor.fetchone()

    connection.close()

    if existing_admin:

        return False

    create_user(
        name="SupportIQ Administrator",
        email="admin@supportiq.com",
        password="Admin@123",
        role="Admin",
    )

    return True


# ============================================================
# INITIALIZE AUTHENTICATION
# ============================================================

def initialize_authentication():
    """
    Initialize the authentication system.

    Creates the users table and ensures that
    a default admin account exists.
    """

    create_users_table()

    try:

        create_default_admin()

    except ValueError:

        pass