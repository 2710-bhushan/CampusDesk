# Smart Campus Complaint Portal

A modern ticketing and issue tracking web application for college campuses. It allows students to report infrastructure, IT, or hostel issues, while staff members can assign, track, and update these issues until they are resolved.

## Features

- **Role-based Authentication:** Student, Staff, and Admin roles.
- **Dedicated Admin Control Panel:** A centralized tabbed workspace for Administrators.
- **Advanced Data Analytics:** Dynamic Chart.js visualizations tracking status distributions, categories, and 7-day filing trends.
- **User Account Management:** Add new campus accounts, update user roles, assign departments, or delete profiles directly.
- **Ticket Database Management:** Monitor all submitted tickets, edit statuses/assignees, or delete items.
- **System Audit Logs:** Review full chronological history logs of all ticket content updates and state changes.
- **Issue Filing:** Form to submit new complaints with a category, description, and location.
- **Status Stepper & Timeline Log:** Detailed audit trails of state changes (Open &rarr; In Progress &rarr; Resolved).
- **Admin Assignment Dashboard:** Re-assign issues to dedicated staff members.
- **Notifications System:** Real-time state change alerts and updates for students and staff.
- **Search & Filters:** Search issues by title or filter by category and status.

## Technologies Used

- **Backend:** Python 3, Flask, SQLite, Flask-SQLAlchemy, Flask-Login.
- **Frontend:** HTML5, CSS3 (Glassmorphism, Dark Theme, Responsive Flex/Grid), Boxicons.

## Setup & Running

1. Open your terminal in this directory (`1-smart-complaint-portal`).
2. Install the requirements:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the Flask development server:
   ```bash
   python app.py
   ```
4. Access the web interface at `http://127.0.0.1:5000`.

## Demo Credentials

- **Admin Account:** `admin@campus.edu` | Password: `admin123`
- **Staff (IT Support):** `staff1@campus.edu` | Password: `staff123`
- **Staff (Hostel warden):** `staff2@campus.edu` | Password: `staff123`
- **Student Account:** `student@campus.edu` | Password: `student123`
