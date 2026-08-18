# 🛠️ SupportIQ — AI Support Ticket Intelligence Platform

SupportIQ is an AI-powered IT support ticket management platform built with Python and Streamlit.

The platform helps support teams manage the complete ticket lifecycle — from ticket creation and authentication to AI-based ticket analysis, team assignment, SLA monitoring, resolution guidance, customer communication, and analytics.

---

## 🚀 Key Features

### 🎫 Ticket Management
- Create and manage support tickets
- Track ticket status
- Set ticket priority and category
- Add agent resolution notes
- View ticket activity history

### 🧠 AI Ticket Intelligence
- Predict ticket category
- Recommend ticket priority
- Recommend the appropriate support team
- Identify relevant ticket keywords
- Find similar historical tickets
- Generate suggested resolutions

### 👥 Intelligent Ticket Assignment
- Automatically assign tickets to appropriate support teams
- Provide an explanation for assignment decisions
- Manually reassign tickets when required

### ⏱️ SLA Management
- Track response and resolution deadlines
- Display SLA status
- Identify approaching SLA deadlines
- Detect SLA breaches
- Provide an SLA escalation queue

### 📚 Knowledge Base
- Match tickets with relevant knowledge articles
- Provide knowledge-based recommendations
- Use historical support information to assist resolution

### 🤖 AI Resolution Assistance
- Generate AI-powered resolution guidance
- Generate customer-facing responses
- Allow support agents to review AI-generated responses before sending

### 🔐 Authentication & Role-Based Access
SupportIQ provides role-based access for:

- **Customer**
- **Agent**
- **Admin**

Different roles receive access to different areas of the platform.

### 📊 Dashboards & Analytics
- Support ticket dashboard
- Agent workspace
- Admin dashboard
- Ticket management
- Analytics dashboard
- Customer dashboard
- Customer portal

---

## 🏗️ Application Architecture

```text
                    ┌─────────────────────┐
                    │     Streamlit UI    │
                    └──────────┬──────────┘
                               │
              ┌────────────────┼────────────────┐
              │                │                │
              ▼                ▼                ▼
        Authentication    Ticket Management   Dashboards
              │                │                │
              └────────────────┼────────────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │   AI Intelligence   │
                    ├─────────────────────┤
                    │ Classification       │
                    │ Priority Prediction  │
                    │ Team Recommendation  │
                    │ Similar Tickets      │
                    │ Resolution Guidance  │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │   Support Engines   │
                    ├─────────────────────┤
                    │ Assignment Engine   │
                    │ SLA Engine           │
                    │ Knowledge Base       │
                    │ Customer Response    │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │   SQLite Database   │
                    └─────────────────────┘