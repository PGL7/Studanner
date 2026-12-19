
import json
from datetime import date, timedelta
from pathlib import Path
from uuid import uuid4

import streamlit as st

DATA_FILE = Path("tasks.json")


def load_tasks():
    if DATA_FILE.exists():
        try:
            tasks = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []
        # Tasks saved by older versions have no id.
        for task in tasks:
            task.setdefault("id", uuid4().hex)
        return tasks
    return []


def save_tasks(tasks):
    DATA_FILE.write_text(
        json.dumps(tasks, indent=4),
        encoding="utf-8"
    )


if "tasks" not in st.session_state:
    st.session_state.tasks = load_tasks()

st.set_page_config(
    page_title="Studanner",
    page_icon="📚",
    layout="centered"
)

st.title("Studanner")
st.subheader("Your personal study planner")

st.write(
    "Organize your university tasks, "
    "track your progress, and plan your study time."
)

st.divider()
st.header("Study dashboard")

tasks = st.session_state.tasks
today = date.today()
completed_tasks = [task for task in tasks if task.get("completed", False)]
incomplete_tasks = [task for task in tasks if not task.get("completed", False)]

overdue_tasks = []
upcoming_tasks = []
for task in incomplete_tasks:
    due_date_value = task.get("due_date")
    if not due_date_value:
        continue
    try:
        due_date = date.fromisoformat(due_date_value)
    except (TypeError, ValueError):
        continue
    if due_date < today:
        overdue_tasks.append((due_date, task))
    elif due_date <= today + timedelta(days=7):
        upcoming_tasks.append((due_date, task))

remaining_hours = sum(
    task.get("hours", 0) or 0 for task in incomplete_tasks
)
completion_rate = len(completed_tasks) / len(tasks) if tasks else 0

with st.container(horizontal=True):
    st.metric("Total tasks", len(tasks), border=True)
    st.metric("Completed", len(completed_tasks), border=True)
    st.metric(
        "Overdue / due in 7 days",
        f"{len(overdue_tasks)} / {len(upcoming_tasks)}",
        border=True,
    )
    st.metric("Study hours remaining", f"{remaining_hours:g} h", border=True)
    st.metric("Overall progress", f"{completion_rate:.0%}", border=True)

deadline_column, progress_column = st.columns(2)
with deadline_column:
    with st.container(border=True):
        st.subheader("Deadlines")
        if overdue_tasks:
            st.warning(f"{len(overdue_tasks)} overdue task(s)")
            for due_date, task in sorted(overdue_tasks, key=lambda item: item[0]):
                st.write(
                    f"**{task.get('name', 'Untitled task')}** — {due_date.isoformat()}"
                )
        if upcoming_tasks:
            st.caption("Due within the next 7 days")
            for due_date, task in sorted(upcoming_tasks, key=lambda item: item[0]):
                st.write(
                    f"**{task.get('name', 'Untitled task')}** — {due_date.isoformat()}"
                )
        if not overdue_tasks and not upcoming_tasks:
            st.write("No overdue or upcoming deadlines.")

with progress_column:
    with st.container(border=True):
        st.subheader("Completion")
        st.write(f"{len(completed_tasks)} of {len(tasks)} tasks completed")
        if tasks:
            st.progress(completion_rate)
        else:
            st.caption("Add a task to start tracking your progress.")

st.divider()
st.header("Add a study task")

with st.form("task_form", clear_on_submit=True):
    task_name = st.text_input("What do you need to study?")
    subject = st.text_input("Subject")
    due_date = st.date_input("Due date (optional)", value=None)
    priority = st.selectbox("Priority", ["Low", "Medium", "High"], index=1)
    estimated_hours = st.number_input(
        "Estimated study hours",
        min_value=0.5,
        max_value=100.0,
        value=2.0,
        step=0.5
    )

    submitted = st.form_submit_button("Add task")

if submitted:
    if task_name.strip() and subject.strip():
        new_task = {
            "id": uuid4().hex,
            "name": task_name.strip(),
            "subject": subject.strip(),
            "hours": estimated_hours,
            "completed": False,
            "due_date": due_date.isoformat() if due_date else None,
            "priority": priority
        }

        st.session_state.tasks.append(new_task)
        save_tasks(st.session_state.tasks)
        # Rerun so the dashboard above includes the new task.
        st.session_state.task_saved = True
        st.rerun()
    else:
        st.warning("Please enter both a task name and a subject.")

if st.session_state.pop("task_saved", False):
    st.success("Task saved successfully!")

st.divider()
st.header("Your study tasks")

if not st.session_state.tasks:
    st.info("No tasks yet. Add your first study task above.")
else:
    for i, task in enumerate(st.session_state.tasks):
        with st.container(border=True):
            st.markdown(f"**{task['name']}**")
            st.caption(f"Subject: {task['subject']}")
            st.write(f"Estimated time: {task['hours']} hours")
            st.write(f"Priority: {task.get('priority', 'Medium')}")

            due_date = task.get("due_date")
            if due_date:
                st.write(f"Due date: {due_date}")
            else:
                st.write("Due date: Not set")

            completed = st.checkbox(
                "Completed",
                value=task.get("completed", False),
                key=f"completed_{task['id']}"
            )

            if completed != task.get("completed", False):
                task["completed"] = completed
                save_tasks(st.session_state.tasks)
                st.rerun()

            if st.button("Delete task", key=f"delete_{task['id']}"):
                st.session_state.tasks.pop(i)
                save_tasks(st.session_state.tasks)
                st.rerun()
