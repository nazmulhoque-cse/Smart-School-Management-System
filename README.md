# Smart School Management System (SSMS)

Academic web application built with Python Flask + SQLite + HTML/CSS. Covers the supplied SRS Version 1.0 scope: login and roles, students, teachers, classes, attendance, fees, examinations/results, notices, dashboard, and database backup.

## Run in VS Code (Windows)
1. Extract the ZIP and open the `SSMS_Project` folder in VS Code.
2. Open Terminal > New Terminal.
3. Run:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python app.py
   ```
   If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate again.
4. Open http://127.0.0.1:5000

## Demo accounts
- Administrator: `admin` / `Admin@123`
- Teacher: `teacher` / `Teacher@123`
- Student: `student` / `Student@123`
- Guardian: `guardian` / `Guardian@123`

These are fictional demo accounts. Change passwords and remove demo records before real use. Never publish real student data or the SQLite database to GitHub.

## GitHub upload
Create an empty repository on GitHub, then run these commands in the VS Code terminal:
```bash
git init
git add .
git commit -m "Initial SSMS project"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```
Replace the URL with your repository URL. GitHub sign-in/authorization is required.

## Notes
- SQLite database is created automatically at `instance/ssms.db`.
- Admin can download a database backup from the Backup page.
- Fee rows are recorded as Paid or Due; due totals are the sum of rows marked Due.
- Demo result rule is 33% = Pass; confirm the official school grading scale before final use.
- Online payment, SMS/email gateway, biometric attendance, bus tracking, online classes, library management and mobile app are outside SRS Version 1.0.
- This is an academic local demo, not a production-ready school information system.
