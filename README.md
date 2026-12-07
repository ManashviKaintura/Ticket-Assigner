# AI-Based Intelligent Helpdesk Ticket Routing and Resolution System

A local Flask + SQLite + scikit-learn college project with three role-based workflows: **User**, **Ticket Assigner**, and **Support Agent**.

## Demo accounts

These accounts are created automatically on first startup. Passwords are stored in SQLite only as Werkzeug hashes.

- User: `user@helpdesk.com` / `User@123`
- Ticket Assigner: `assigner@helpdesk.com` / `Assign@123`
- Agent 1: `agent1@helpdesk.com` / `Agent@123`
- Agent 2: `agent2@helpdesk.com` / `Agent@123`
- Agent 3: `agent3@helpdesk.com` / `Agent@123`

Normal Sign Up always creates a **User** account; it cannot create privileged Assigner or Agent roles.

## Role workflow

1. User signs in and creates a ticket.
2. TF-IDF + Logistic Regression predicts its category; skill rules identify required skills.
3. Ticket is saved as **Waiting for Assignment**.
4. Assigner opens the Unassigned queue and sees the AI Top 3 agents using skill match, similar-ticket experience, success, workload/availability and experience.
5. Assigner makes the final choice. Assignment and reassignment history is saved.
6. Only the selected support agent sees the ticket in their agent dashboard.
7. Agent clicks **Start Working**, adds resolution notes, and marks it **Resolved**.
8. User logs back in and sees the assigned agent, status and resolution in My Tickets.

## Run on Windows / VS Code

Open the folder containing `app.py` in VS Code, then run:

```bash
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`.

The included historical CSV data and trained models are already present. To regenerate them deliberately, run `python generate_data.py` and `python train_model.py` before starting the app.

## Main technologies

Python, Flask, SQLite, Pandas, NumPy, scikit-learn, Joblib, HTML, CSS, JavaScript and Chart.js.

## Security / access control

Passwords use Werkzeug hashing. Flask sessions store login state. Role-protected routes prevent users, assigners and agents from opening each other's private pages. User ticket details are ownership checked; agent ticket routes only return tickets assigned to that agent; only the Assigner can assign/reassign tickets.

## Role selector and workflow (updated)
The login screen now requires choosing **User / Customer**, **Ticket Assigner**, or **Support Agent** before entering credentials. The selected role must match the account role.

- User: creates tickets and tracks only their own tickets.
- Ticket Assigner: receives new unassigned tickets, reviews AI Top-3 recommendations, and makes the final assignment.
- Support Agent: receives only tickets assigned to that agent, starts work, enters resolution notes, and resolves them.

A user-submitted ticket is saved as `Waiting for Assignment`, appears in the assigner's Unassigned queue, and after assignment appears in the chosen agent's Assigned Tickets inbox. Status/resolution updates then appear back in the user's My Tickets view.

The recommendation score was also revised to reduce ties. It now combines continuous skill-text similarity, exact required-skill coverage, similar-ticket experience, category-specific resolved-ticket experience, historical success, workload/capacity, availability, and experience. Scores are calculated from each agent's own profile/history rather than adding arbitrary random differences.


## Similar-ticket comparison fix
Similar resolved tickets now use blended word/phrase TF-IDF and character n-gram cosine similarity, deduplicate repeated historical cases, and display distinct two-decimal similarity scores for more useful comparison.

## Role accounts (updated)
There are no demo credentials displayed or auto-created in this version. Use **Sign Up** to create a User, Ticket Assigner, or Support Agent account. When creating an Agent account, enter comma-separated technical skills; these become part of that agent's recommendation profile. At login, select the same role used during signup. Role-protected Flask routes keep the three interfaces separate.

## Recommendation comparison
The Ticket Assigner sees the Top 3 agents with separate suitability percentages plus skills, relevant-category resolved-ticket experience, current workload, and a generated explanation. Scores are computed from skill coverage/TF-IDF similarity, similar-ticket history, category expertise, historical success, workload/availability, and experience; no random offsets are used to force differences.

## Historical agent login accounts
On startup, every historical agent is linked to a real Support Agent login while preserving the same Agent ID used by recommendations and assignments.

- `A001` / Agent 1 -> `agent1@helpdesk.com`
- `A002` / Agent 2 -> `agent2@helpdesk.com`
- ...
- `A029` / Agent 29 -> `agent29@helpdesk.com`
- `A030` / Agent 30 -> `agent30@helpdesk.com`

Password for all automatically linked historical agent accounts: `Agent@123`

The Ticket Assigner's Top-3 cards show both the Agent ID and login email. When the assigner assigns a ticket to one of these agents, logging in as Support Agent with that exact email opens the same agent profile, so the ticket appears under **My Assigned Tickets**.
