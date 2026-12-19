
import json
from datetime import date, timedelta
from pathlib import Path
from uuid import uuid4

import streamlit as st

DATA_FILE = Path("tasks.json")
ICON_FILE = Path(__file__).parent / "assets" / "icon.png"
PRIORITIES = ["Low", "Medium", "High"]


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


def parse_due_date(task):
    try:
        return date.fromisoformat(task.get("due_date"))
    except (TypeError, ValueError):
        return None


def task_priority(task):
    priority = task.get("priority")
    return priority if priority in PRIORITIES else "Medium"


def task_fields(task):
    """Show the task inputs, filled in from task, and return their values."""
    name = st.text_input(
        "What do you need to study?", value=task.get("name", "")
    )
    subject = st.text_input("Subject", value=task.get("subject", ""))
    due_date = st.date_input("Due date (optional)", value=parse_due_date(task))
    priority = st.selectbox(
        "Priority", PRIORITIES, index=PRIORITIES.index(task_priority(task))
    )
    hours = st.number_input(
        "Estimated study hours",
        min_value=0.5,
        max_value=100.0,
        value=float(task.get("hours", 2.0)),
        step=0.5
    )
    return {
        "name": name.strip(),
        "subject": subject.strip(),
        "hours": hours,
        "due_date": due_date.isoformat() if due_date else None,
        "priority": priority
    }


def sort_tasks(tasks, order):
    """Return tasks in display order, with completed tasks last."""
    def by_deadline(task):
        return parse_due_date(task) or date.max

    def by_priority(task):
        return -PRIORITIES.index(task_priority(task))

    if order == "Deadline":
        def key(task):
            return by_deadline(task), by_priority(task)
    elif order == "Priority":
        def key(task):
            return by_priority(task), by_deadline(task)
    else:
        return list(tasks)
    return sorted(
        tasks, key=lambda task: (task.get("completed", False), key(task))
    )


@st.dialog("Edit task", on_dismiss="rerun")
def edit_task(task):
    with st.form(f"edit_form_{task['id']}"):
        values = task_fields(task)
        saved = st.form_submit_button("Save changes", type="primary")
    if saved:
        if values["name"] and values["subject"]:
            task.update(values)
            save_tasks(st.session_state.tasks)
            st.rerun()
        else:
            st.warning("Please enter both a task name and a subject.")


if "tasks" not in st.session_state:
    st.session_state.tasks = load_tasks()

st.set_page_config(
    page_title="Studanner",
    page_icon=str(ICON_FILE),
    layout="centered"
)

with st.container(horizontal=True, vertical_alignment="center"):
    st.image(str(ICON_FILE), width=110, alt="Studanner logo")
    with st.container():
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
    due_date = parse_due_date(task)
    if due_date is None:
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
    values = task_fields({})
    submitted = st.form_submit_button("Add task")

if submitted:
    if values["name"] and values["subject"]:
        new_task = {"id": uuid4().hex, "completed": False, **values}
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
    order = st.segmented_control(
        "Sort by",
        ["Deadline", "Priority", "Date added"],
        default="Deadline",
        required=True
    )
    for task in sort_tasks(st.session_state.tasks, order):
        with st.container(border=True):
            st.markdown(f"**{task['name']}**")
            st.caption(f"Subject: {task['subject']}")
            st.write(f"Estimated time: {task['hours']} hours")
            st.write(f"Priority: {task_priority(task)}")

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

            with st.container(horizontal=True):
                if st.button("Edit task", key=f"edit_{task['id']}"):
                    edit_task(task)
                if st.button("Delete task", key=f"delete_{task['id']}"):
                    st.session_state.tasks.remove(task)
                    save_tasks(st.session_state.tasks)
                    st.rerun()
