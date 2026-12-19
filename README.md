# Studanner

<img src="assets/logo.png" alt="Studanner logo" width="240">

Studanner is a smart study planner that helps university students organize academic tasks, estimate study time, track progress, and manage their study schedules efficiently.

## Features

- Add, edit, complete and delete study tasks
- Set a subject, priority, estimated hours and optional due date for each task
- Sort tasks by deadline, priority or date added
- See overdue and upcoming deadlines, study hours remaining and overall progress

Planned: a study scheduler that spreads the remaining hours across the days before each deadline.

## Setup

You need Python 3.11 or newer.

1. Clone the repository:

   ```
   git clone https://github.com/PGL7/Studanner.git
   cd Studanner
   ```

2. Create and activate a virtual environment.

   Windows (PowerShell):

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   macOS or Linux:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install the dependencies and start the app:

   ```
   python -m pip install -r requirements.txt
   python -m streamlit run app.py
   ```

The app opens at http://localhost:8501.

## Your data

Tasks are saved in `tasks.json` in the folder you start the app from. Git ignores this file, so your tasks stay on your computer.

## License

[MIT](LICENSE)
