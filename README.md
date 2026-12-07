# AI-Based Intelligent Helpdesk Ticket Routing and Resolution System

An intelligent full-stack Helpdesk Management System that uses **Machine Learning, Natural Language Processing (NLP), and recommendation techniques** to analyze support tickets and recommend the most suitable support agents.

The primary objective of the project is to reduce incorrect ticket assignments, unresolved tickets, workload imbalance, and resolution time by helping the helpdesk assign the **right ticket to the right agent**.

---

## Project Overview

Traditional helpdesk systems may assign tickets manually or using simple category-based routing. This can result in:

- Tickets being assigned to agents without the required skills
- Increased ticket resolution time
- Unnecessary ticket reassignment
- Uneven workload distribution
- Tickets remaining unresolved
- Underutilization of historical ticket-resolution knowledge

This project introduces an intelligent ticket-routing system.

When a user submits a support ticket, the system:

1. Analyzes the ticket description
2. Predicts the ticket category
3. Identifies the technical skills required
4. Searches for similar previously resolved tickets
5. Evaluates available support agents
6. Recommends the **Top 3 most suitable agents**
7. Provides a suitability score and explanation for each recommendation
8. Allows the Ticket Assigner to make the final assignment
9. Sends the ticket to the selected Support Agent
10. Allows the agent to accept, work on, and resolve the ticket
11. Allows the original user to track the complete ticket lifecycle

The system follows a **human-in-the-loop approach**: AI recommends suitable agents, but the Ticket Assigner makes the final assignment decision.

---

# Main Workflow

```text
User Raises Ticket
        |
        v
Ticket Title + Description + Priority
        |
        v
AI / NLP Analysis
        |
        +----> Ticket Category Prediction
        |
        +----> Required Skill Detection
        |
        +----> Similar Ticket Retrieval
        |
        v
Agent Recommendation Engine
        |
        v
Top 3 Suitable Agents
        |
        v
Ticket Assigner
        |
        v
Selects One Recommended Agent
        |
        v
Selected Support Agent
        |
        v
Accept Ticket
        |
        v
Start Working
        |
        v
Resolve Ticket
        |
        v
User Sees Final Status & Resolution
```

---

# User Roles

The application contains three separate role-based interfaces.

## 1. User / Customer

The User can:

- Create an account
- Login as User
- Raise support tickets
- Enter ticket title and description
- Select ticket priority
- View AI analysis
- Track submitted tickets
- View ticket status
- View assigned support agent
- View final resolution
- Access only their own tickets

Typical workflow:

```text
Login
→ Create Ticket
→ Submit Ticket
→ Waiting for Assignment
→ Assigned
→ In Progress
→ Resolved
```

---

## 2. Ticket Assigner

The Ticket Assigner acts as the human decision-maker between the AI recommendation system and support agents.

The Assigner can:

- View newly submitted/unassigned tickets
- Open ticket details
- View predicted ticket category
- View required technical skills
- View similar resolved tickets
- View suggested resolutions
- View the AI-generated Top 3 agents
- Compare suitability percentages
- View agent skills
- View agent email/ID
- View relevant experience
- View current workload
- Assign a ticket to one of the recommended agents
- Monitor tickets
- Monitor at-risk tickets
- Reassign tickets when necessary
- View analytics

AI provides recommendations, but the **Ticket Assigner makes the final assignment decision**.

---

## 3. Support Agent

Each support agent has an individual login account.

The Support Agent can:

- Login using their agent email
- View only tickets assigned to them
- Accept assigned tickets
- Start working on tickets
- Update ticket status
- Enter resolution notes
- Mark tickets as resolved
- View their assigned workload

Ticket lifecycle:

```text
Pending Agent Acceptance
        ↓
Accepted / Assigned
        ↓
In Progress
        ↓
Resolved
```

---

# Historical Agent Login Accounts

Historical agents are connected to login accounts so that an agent recommended by the AI can also log into the system and receive the assigned ticket.

For example:

```text
Agent 29
Agent ID: A029
Email: agent29@helpdesk.com
```

For the project/demo environment, agent accounts use:

```text
Password: Agent@123
```

Example:

```text
Email: agent29@helpdesk.com
Password: Agent@123
Role: Support Agent
```

> **Note:** These shared credentials are intended only for local demonstration/testing. A production deployment should require unique strong passwords, password reset flows, secrets management, HTTPS, CSRF protection, rate limiting, and additional authentication controls.

---

# AI / Machine Learning Methodology

The project uses simple and explainable Machine Learning and NLP techniques.

## 1. TF-IDF

**TF-IDF (Term Frequency–Inverse Document Frequency)** converts ticket text into numerical features.

Ticket descriptions such as:

```text
VPN authentication fails after password change
```

cannot directly be processed by a traditional machine-learning classifier.

TF-IDF converts important words into numerical representations.

Words such as:

```text
VPN
Authentication
Password
Network
```

receive meaningful feature values based on their importance within the dataset.

---

## 2. Logistic Regression

A **Logistic Regression classifier** is used for automatic ticket category prediction.

Flow:

```text
Ticket Title + Description
        ↓
TF-IDF Vectorization
        ↓
Numerical Feature Vector
        ↓
Logistic Regression
        ↓
Predicted Category
```

Example:

```text
Input:
"VPN authentication fails after password change"

Predicted Category:
Network
```

Possible categories include:

- Account
- Cloud
- Database
- Email
- Hardware
- Network
- Security
- Software

---

# Required Skill Detection

After predicting the ticket category, the system identifies the technical skills required to resolve the ticket.

The system combines:

- Predicted ticket category
- Technical keywords
- Skill mappings

Example:

```text
Ticket:
VPN authentication error after changing password

Required Skills:
- VPN
- Networking
- Authentication
- Password Management
```

---

# Intelligent Agent Recommendation

The main feature of the project is the **Top 3 Agent Recommendation System**.

The recommendation engine evaluates agents using several factors, including:

- Required skill match
- Similar/relevant ticket experience
- Historical resolution performance
- Current workload
- Maximum workload capacity
- Availability
- Technical experience

The system produces different suitability percentages for different agents.

Example:

```text
#1 Agent 29 — 58.9%
#2 Agent 12 — 52.4%
#3 Agent 07 — 46.8%
```

The scores are calculated from agent/ticket characteristics and are not randomly generated.

---

# Explainable Recommendations

The system does not only display an agent score.

It also explains why an agent was recommended.

Example:

```text
Agent 29
Suitability: 58.9%

Skills:
Authentication, Cloud, Cybersecurity,
Networking, Password Management, VPN

Current Workload:
7 / 9

Reason:
Matches 4/5 required skills,
has experience resolving Network tickets,
has strong historical resolution performance,
is
