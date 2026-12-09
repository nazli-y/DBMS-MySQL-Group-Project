# Campus Library and Equipment Lending Management System

## Project Overview

A database management application for borrowing, returning, and reserving campus resources. Administrators manage users, inventory, and lending transactions, while borrowers can view available items, make reservations, and access their own loan records.

## Team Members

- Mariella Aletti — User Management
- Sofia Morgillo — Inventory Management
- Nazli Yaglidere — Loan Management
- Austin Margiela — Reservations and Audit Tracking

## Technologies

MySQL, Python Flask, HTML, JavaScript, and GitHub.

## Setup Instructions

### 1. Install Dependencies

Open a terminal in the project folder and run:

```bash
python -m pip install -r requirements.txt
```

### 2. Database Setup

Connect to your local MySQL server using DBeaver or MySQL Workbench. For a fresh database, execute the SQL scripts in the following order:

1. `schema.sql`
2. `users.sql`
3. `items.sql`
4. `reservations.sql`
5. `loans.sql`
6. `audit.sql`
7. `sample_data.sql`

### 3. Database Connection

Copy `db.example.json` to `db.json` and update it with your local MySQL credentials.

Do not commit `db.json` to GitHub.

### 4. Set Flask Secret Key

**Windows (PowerShell):**

```powershell
$env:FLASK_SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")
```

**macOS/Linux:**

```bash
export FLASK_SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
```

This prevents the `KeyError: 'FLASK_SECRET_KEY'` error. Repeat this step whenever you open a new terminal.

### 5. Run the Application

In the same terminal, run:

```bash
python app.py
```

Use `python3` instead of `python` if required by your system.

Open http://localhost:8080 in your browser.

## Sample Accounts

| Email | Role |
|---|---|
| sarah@example.com | Admin |
| john@example.com | Borrower |
| emily@example.com | Borrower |

Password for all sample accounts: `Campus123!`

## Testing

The main user, inventory, loan, reservation, and audit functionality was tested during integration. Business rules, duplicate transaction prevention, reservation priority, and role-based permissions were verified in the tested scenarios.

Minor navigation inconsistencies remain. If a Home link does not work, return to http://localhost:8080 directly.

This application was developed as a semester project for the Database Management Systems course.
