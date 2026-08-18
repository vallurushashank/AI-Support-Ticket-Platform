from auth import (
    initialize_authentication,
    create_user,
)

initialize_authentication()

create_user(
    name="Test Customer",
    email="customer@supportiq.com",
    password="Customer@123",
    role="Customer",
)

print("Customer account created successfully.")