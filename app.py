
import streamlit as st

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

task_name = st.text_input("What do you need to study?")
subject = st.text_input("Subject")
estimated_hours = st.number_input(
    "Estimated study hours",
    min_value=0.5,
    max_value=100.0,
    value=2.0,
    step=0.5
)

if st.button("Add task"):
    if task_name.strip() and subject.strip():
        st.success(f"Task added: {task_name}")
        st.write(f"Subject: {subject}")
        st.write(f"Estimated time: {estimated_hours} hours")
    else:
        st.warning("Please enter both a task name and a subject.")
