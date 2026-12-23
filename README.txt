PURRPLELAB SCHOOL MANAGEMENT - LOCAL LAPTOP DEMO

WINDOWS QUICK START
1. Extract this ZIP to a folder on your laptop.
2. Open that folder in File Explorer.
3. Click the address bar, type cmd, and press Enter.
4. Run these commands one by one:

   py -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   py app.py

5. Open Chrome and visit http://127.0.0.1:5000

DEMO LOGINS
Admin:      admin@purrplelab.demo / Admin@123
Teacher:    teacher@purrplelab.demo / Teacher@123
Accountant: accounts@purrplelab.demo / Accounts@123
Parent:     parent@purrplelab.demo / Parent@123

The first run creates school.db automatically. Your data is stored locally
in that database file.

IMPORTANT
This is a local starter/demo, not a production-ready school ERP. It is not
online and cannot be accessed by parents on other devices. Before using real
student data or hosting online, add production security, strong secrets,
HTTPS, backups, password reset, audit logs, access reviews and privacy checks.
Change demo passwords before any real use.


RENDER FREE HOSTING NOTES
- This package includes render.yaml and Gunicorn for Render deployment.
- Push the extracted project to a GitHub repository, then connect that repo
  to Render and create a Web Service. Render can read render.yaml.
- Free Render web services sleep after 15 minutes without traffic and may
  take about a minute to wake.
- IMPORTANT: Render free web services have ephemeral storage. The included
  SQLite database can be lost on restarts/redeploys. Use fictional demo data
  only. Render free Postgres currently expires after 30 days, so it is not
  suitable as permanent production storage.
