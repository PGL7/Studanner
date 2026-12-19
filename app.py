
import json
import re
from datetime import date, timedelta
from pathlib import Path
from uuid import uuid4

import streamlit as st

DATA_FILE = Path("tasks.json")
ASSETS = Path(__file__).parent / "assets"
ICON_FILE = ASSETS / "icon.png"
PRIORITIES = ["Low", "Medium", "High"]
DEADLINE_GROUPS = [
    "Overdue", "Today", "Tomorrow", "Next 7 days", "Later", "No deadline"
]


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


def task_form(task, button_label):
    """Show a task form and return its values once they are valid."""
    with st.form(f"task_form_{task.get('id', 'new')}", border=False):
        values = task_fields(task)
        submitted = st.form_submit_button(
            button_label, type="primary", width="stretch"
        )
    if submitted:
        if values["name"] and values["subject"]:
            return values
        st.warning("Please enter both a task name and a subject.")
    return None


def save_and_rerun(message):
    """Save the tasks, then redraw the page and show message."""
    save_tasks(st.session_state.tasks)
    st.session_state.message = message
    st.rerun()


@st.dialog("Add a study task", on_dismiss="rerun")
def add_task():
    values = task_form({}, "Add task")
    if values:
        st.session_state.tasks.append(
            {"id": uuid4().hex, "completed": False, **values}
        )
        save_and_rerun("Task added")


@st.dialog("Edit task", on_dismiss="rerun")
def edit_task(task):
    values = task_form(task, "Save changes")
    if values:
        task.update(values)
        save_and_rerun("Changes saved")
    if st.button(
        "Delete task", icon=":material/delete:", type="tertiary"
    ):
        st.session_state.tasks.remove(task)
        save_and_rerun("Task deleted")


def plain(text):
    """Escape Markdown so text the user typed is shown as written."""
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|~$:<>])", r"\\\1", text)


def count(number, noun):
    return f"{number:g} {noun}" if number == 1 else f"{number:g} {noun}s"


def short_date(day):
    text = f"{day.day} {day:%b}"
    return text if day.year == today.year else f"{text} {day.year}"


def deadline_group(task):
    due_date = parse_due_date(task)
    if due_date is None:
        return "No deadline"
    days = (due_date - today).days
    if days < 0:
        return "Overdue"
    if days == 0:
        return "Today"
    if days == 1:
        return "Tomorrow"
    return "Next 7 days" if days < 7 else "Later"


def group_tasks(tasks, group_by):
    """Return (title, tasks) pairs, with the most urgent tasks first."""
    tasks = sorted(
        tasks,
        key=lambda task: (
            parse_due_date(task) or date.max,
            -PRIORITIES.index(task_priority(task))
        )
    )
    if group_by == "Priority":
        titles = PRIORITIES[::-1]
        title_of = task_priority
    elif group_by == "Subject":
        def title_of(task):
            return task.get("subject") or "No subject"

        titles = sorted({title_of(task) for task in tasks}, key=str.lower)
    else:
        titles = DEADLINE_GROUPS
        title_of = deadline_group
    groups = [
        (title, [task for task in tasks if title_of(task) == title])
        for title in titles
    ]
    return [(title, members) for title, members in groups if members]


def task_details(task, group_by=None):
    """Describe a task in one line, leaving out what its group already says."""
    def quiet(text):
        return f":gray[{text}]"

    details = []
    due_date = parse_due_date(task)
    group = deadline_group(task)
    if task.get("completed", False):
        pass
    elif group == "Overdue":
        details.append(f":red[Was due {short_date(due_date)}]")
    elif group in ("Today", "Tomorrow"):
        if group_by != "Deadline":
            details.append(quiet(f"Due {group.lower()}"))
    elif group == "Next 7 days":
        details.append(quiet(f"{due_date:%A}"))
    elif group == "Later":
        details.append(quiet(short_date(due_date)))
    if group_by != "Subject" and task.get("subject"):
        details.append(quiet(plain(task["subject"])))
    details.append(quiet(f"{task.get('hours', 0) or 0:g} h"))
    priority = task_priority(task)
    if group_by != "Priority" and not task.get("completed", False):
        if priority == "High":
            details.append(":orange[High priority]")
        elif priority == "Low":
            details.append(quiet("Low priority"))
    separator = f" {quiet('·')} "
    return f":small[{separator.join(details)}]"


def task_row(task, group_by=None):
    done = task.get("completed", False)
    name = plain(task.get("name") or "Untitled task")
    with st.container(
        horizontal=True, vertical_alignment="center", gap="small"
    ):
        completed = st.checkbox(
            f"Mark {name} as completed",
            value=done,
            key=f"completed_{task['id']}",
            label_visibility="collapsed"
        )
        # The details sit on the right, or below the name on narrow screens.
        with st.container(
            horizontal=True,
            horizontal_alignment="distribute",
            vertical_alignment="center",
            gap="xxsmall"
        ):
            if st.button(
                f"~~{name}~~" if done else name,
                key=f"edit_{task['id']}",
                type="tertiary",
                help="Edit or delete"
            ):
                edit_task(task)
            st.markdown(task_details(task, group_by), width="content")
    if completed != done:
        task["completed"] = completed
        save_and_rerun("Task completed" if completed else "Task reopened")


def week_strip(tasks):
    """Show the next 7 days with the study hours due on each."""
    with st.container(border=True, horizontal=True, wrap=False, gap=None):
        for offset in range(7):
            day = today + timedelta(days=offset)
            hours = sum(
                task.get("hours", 0) or 0
                for task in tasks
                if parse_due_date(task) == day
            )
            number = f"**{day.day}**"
            with st.container(gap=None):
                st.caption(f"{day:%a}", text_alignment="center")
                st.markdown(
                    f":primary[{number}]" if offset == 0 else number,
                    text_alignment="center"
                )
                st.markdown(
                    f":small[:primary[{hours:g} h]]"
                    if hours
                    else ":small[:gray[–]]",
                    text_alignment="center"
                )


if "tasks" not in st.session_state:
    st.session_state.tasks = load_tasks()

st.set_page_config(
    page_title="Studanner",
    page_icon=str(ICON_FILE),
    layout="centered"
)

tasks = st.session_state.tasks
today = date.today()
to_do = [task for task in tasks if not task.get("completed", False)]
completed_tasks = [task for task in tasks if task.get("completed", False)]
overdue = [task for task in to_do if deadline_group(task) == "Overdue"]
remaining_hours = sum(task.get("hours", 0) or 0 for task in to_do)

with st.container(
    horizontal=True,
    horizontal_alignment="distribute",
    vertical_alignment="center"
):
    with st.container(
        horizontal=True,
        vertical_alignment="center",
        width="content",
        gap="small"
    ):
        mode = "dark" if st.context.theme.type == "dark" else "light"
        st.image(str(ICON_FILE), width=40, alt="")
        st.image(
            str(ASSETS / f"wordmark-{mode}.png"), width=136, alt="Studanner"
        )
    if st.button("Add task", icon=":material/add:", type="primary"):
        add_task()

st.space("small")
with st.container(gap=None):
    date_line = f":gray[{today:%A}, {today.day} {today:%B}]"
    if "message" in st.session_state:
        date_line += (
            " :gray[·] :primary[:material/check: "
            f"{st.session_state.pop('message')}]"
        )
    st.markdown(f":small[{date_line}]")
    if to_do:
        headline = (
            f"{count(len(to_do), 'task')}, "
            f"{count(remaining_hours, 'hour')} to go"
        )
    elif tasks:
        headline = "All done. Enjoy the break."
    else:
        headline = "What are you studying first?"
    st.title(headline, anchor=False)
    if tasks:
        summary = f"{len(completed_tasks)} of {len(tasks)} completed"
        if overdue:
            summary = f":red[{len(overdue)} overdue] :gray[· {summary}]"
        else:
            summary = f":gray[{summary}]"
        st.markdown(f":small[{summary}]")
    else:
        st.caption("Add a task to see your deadlines and study hours here.")

if to_do:
    week_strip(to_do)
    with st.container(
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center"
    ):
        group_by = st.segmented_control(
            "Group tasks",
            ["Deadline", "Priority", "Subject"],
            default="Deadline",
            required=True,
            format_func=lambda option: f"By {option.lower()}",
            key="group_by",
            label_visibility="collapsed"
        )
        st.caption("Select a task to edit it", width="content")
    for title, members in group_tasks(to_do, group_by):
        with st.container(gap="xsmall"):
            st.subheader(plain(title), anchor=False)
            for task in members:
                task_row(task, group_by)

if completed_tasks:
    with st.expander(f"Completed ({len(completed_tasks)})"):
        for task in completed_tasks:
            task_row(task)
