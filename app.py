
import json
from datetime import date
from pathlib import Path

import streamlit as st

DATA_FILE = Path("tasks.json")


def load_tasks():
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []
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
st.header("Add a study task")

with st.form("task_form", clear_on_submit=True):
    task_name = st.text_input("What do you need to study?")
    subject = st.text_input("Subject")
    has_due_date = st.checkbox("Set a due date")
    due_date = None
    if has_due_date:
        due_date = st.date_input("Due date", value=date.today())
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
            "name": task_name.strip(),
            "subject": subject.strip(),
            "hours": estimated_hours,
            "completed": False,
            "due_date": due_date.isoformat() if due_date else None,
            "priority": priority
        }

        st.session_state.tasks.append(new_task)
        save_tasks(st.session_state.tasks)
        st.success("Task saved successfully!")
    else:
        st.warning("Please enter both a task name and a subject.")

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
                key=f"completed_{i}"
            )

            if completed != task.get("completed", False):
                task["completed"] = completed
                save_tasks(st.session_state.tasks)

            if st.button("Delete task", key=f"delete_{i}"):
                st.session_state.tasks.pop(i)
                save_tasks(st.session_state.tasks)
                st.rerun()

completed_count = sum(
    task.get("completed", False)
    for task in st.session_state.tasks
)

st.divider()
st.subheader("Your progress")
st.write(
    f"{completed_count} of {len(st.session_state.tasks)} tasks completed"
)

if st.session_state.tasks:
    st.progress(completed_count / len(st.session_state.tasks))
