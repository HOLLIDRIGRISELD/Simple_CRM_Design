# Simple Customer Relationship Management (CRM) System

A secure, role-based web application designed to manage client interactions, track employee performance, and analyze business data. Built using **Python (Flask)** and **SQLite**, structured on the **MVC (Model-View-Controller)** architectural pattern.

## Project Overview

This project is a full-stack CRM solution that demonstrates the practical application of software engineering principles, including **Role-Based Access Control (RBAC)**, **Database Normalization (3NF)**, and **Secure Session Management**.

The system isolates workflows for three distinct user types—Administrators, Managers, and Employees—ensuring data integrity and operational efficiency.

## Key Features

### Security & Authentication
* **Secure Login:** Implementation of `Werkzeug` security library for password hashing.
* **Role-Based Access Control (RBAC):** Middleware decorators ensure users can only access routes authorized for their specific role.
* **Session Management:** Server-side session validation to prevent unauthorized access.
* **SQL Injection Prevention:** Utilization of parameterized queries and ORM methods.

### User Roles & Capabilities

**1. Administrator**
* **User Management:** Create, Read, Update, and Disable user accounts (CRUD).
* **System Oversight:** View all active users and manage access privileges.

**2. Manager**
* **Analytics Dashboard:** Visual representation of KPIs (e.g., New Customers, At-Risk Clients).
* **Risk Analysis:** automated identification of customers with "no-response" status.
* **Data Export:** Capability to export the customer database to CSV for external reporting.

**3. Employee**
* **Customer Portfolio:** Searchable, responsive list of assigned customers.
* **Interaction Logging:** Timeline view of client history with the ability to log calls, emails, and meetings.
* **Status Tracking:** Real-time updates of customer status (Active, Lead, Inactive).

## Tech Stack

| Component | Technology |
| :--- | :--- |
| **Backend** | Python 3.x, Flask |
| **Database** | SQLite (Relational DB) |
| **Frontend** | HTML5, CSS3 (Bootstrap), JavaScript, Jinja2 Templating |
| **Security** | Werkzeug (Hashing) |
| **Architecture** | MVC (Model-View-Controller) |

## Architecture

The application follows the **MVC Pattern** to separate concerns and ensure maintainability:

* **Model:** SQLite database schema managing Users, Customers, and Interactions.
* **View:** Jinja2 templates rendering the UI with a custom glass-morphism CSS design.
* **Controller:** Flask routes handling business logic, authentication, and data processing.


## ⚙️ Installation & Setup

To run this project locally, follow these steps:

1.  **Clone the repository**
    ```bash
    git clone [https://github.com/HOLLIDRIGRISELD/Simple_CRM_Design.git](https://github.com/HOLLIDRIGRISELD/Simple_CRM_Design.git)
    cd Simple_CRM_Design
    ```

2.  **Create a Virtual Environment** (Optional but recommended)
    ```bash
    python -m venv venv
    # Windows
    venv\Scripts\activate
    # Mac/Linux
    source venv/bin/activate
    ```

3.  **Install Dependencies**
    ```bash
    pip install flask
    ```

4.  **Run the Application**
    ```bash
    python app.py
    ```

5.  **Access the System**
    Open your browser and navigate to: `http://127.0.0.1:5000`

    * **Default Password for all test accounts:** `1234`

## Project Structure

```text
/Simple_CRM_Design
│
├── app.py                 # Main application entry point (Controller)
├── database.db            # SQLite Database
├── static/                # CSS, JavaScript, Images
├── templates/             # Jinja2 HTML Templates (View)
└── README.md              # Project Documentation
