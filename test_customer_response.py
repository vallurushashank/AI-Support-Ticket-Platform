from customer_response import generate_customer_response


subject = "Unable to connect to company Wi-Fi"

description = """
User is unable to connect to the company Wi-Fi.
They have already tried reconnecting once.
"""

category = "Network"
priority = "Medium"

knowledge_solution = """
Try these steps:

1. Make sure Wi-Fi is enabled on the device.
2. Disconnect from the corporate Wi-Fi network.
3. Reconnect using the correct credentials.
4. Restart the device if the connection still fails.
5. If the issue continues, contact the network support team.
"""

ai_guidance = """
Recommended Resolution:
Follow the steps in the knowledge base article
to resolve Wi-Fi connection issues.

Steps:

1. Check if Wi-Fi is enabled on the device.
2. Disconnect from the corporate Wi-Fi network
   and reconnect using the correct credentials.
3. Restart the device if the connection still fails.

Escalation:
Escalate to the Network Support Team if the
troubleshooting steps do not resolve the issue.
"""


response = generate_customer_response(
    subject,
    description,
    category,
    priority,
    knowledge_solution,
    ai_guidance,
)


print("\n==============================")
print("AI CUSTOMER RESPONSE")
print("==============================")
print()
print(response)