# Smart School Management System (SSMS)

A web-based School Management System developed using Python Flask, SQLite, HTML, and CSS.

## Project Overview

The Smart School Management System (SSMS) is designed to simplify and manage daily school activities through a centralized web application. It provides role-based access for administrators, teachers, students, and guardians.

## Key Features

- Role-Based Login System
- Admin Dashboard
- User Management
- Student Management
- Teacher Management
- Class Management
- Attendance Management
- Fee Management
- Examination and Marks Management
- Result Management
- Notice Management
- Database Backup

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend Programming |
| Flask | Web Framework |
| SQLite | Database |
| HTML | Web Structure |
| CSS | User Interface |
| Git & GitHub | Version Control |

## Project Structure

```text
SSMS_Project/
│
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── static/
│   └── style.css
│
└── templates/
    ├── base.html
    ├── dashboard.html
    ├── login.html
    ├── students.html
    ├── teachers.html
    ├── classes.html
    ├── attendance.html
    ├── fees.html
    ├── exams.html
    ├── marks.html
    ├── results.html
    ├── notices.html
    ├── users.html
    ├── profile.html
    └── error.html
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/nazmulhoque-cse/Smart-School-Management-System.git
```

### 2. Open Project Folder

```bash
cd Smart-School-Management-System
```

### 3. Create Virtual Environment

```bash
python -m venv .venv
```

### 4. Activate Virtual Environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 5. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 6. Run the Application

```bash
python app.py
```

### 7. Open in Browser

```text
http://127.0.0.1:5000
```

## Demo Login Credentials

| Role | Username | Password |
|---|---|---|
| Administrator | admin | Admin@123 |
| Teacher | teacher | Teacher@123 |
| Student | student | Student@123 |
| Guardian | guardian | Guardian@123 |

**Note:** These are academic demonstration credentials only. Change them before any real deployment.

## Project Screenshot

![SSMS Dashboard](screenshots/dashboard.png)

## Project Purpose

This project is developed for academic purposes and as a personal software development portfolio project.

## Author

**Nazmul Hoque**

GitHub: https://github.com/nazmulhoque-cse

## License

This project is currently intended for academic and portfolio use.