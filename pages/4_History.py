import streamlit as st

from src.database import review_queue, review_feedback, clear, delete, feedback, saved_pdf, FEEDBACK
from src.ui import setup, filtered

setup("Scan History")
df = filtered()
query = st.text_input("Search by ID, source, version or warning").strip().casefold()
if query:
    df = df[df.astype(str).agg(" ".join, axis=1).str.casefold().str.contains(query, regex=False)]
if df.empty:
    st.info("No matching scans.")
    st.stop()
st.dataframe(df, hide_index=True, width="stretch")
st.download_button("Export filtered CSV", df.to_csv(index=False), "history.csv", "text/csv")
pair = st.multiselect("Compare two scan IDs", df.id.tolist(), max_selections=2)
if len(pair) == 2:
    st.table(df.set_index("id").loc[pair].T.astype(str))
with st.expander("Previous reports and feedback", expanded=True):
    scan_id = int(st.selectbox("Review scan", df.id.tolist()))
    pdf = saved_pdf(scan_id)
    if pdf:
        st.download_button("Download saved PDF", pdf, f"JobShield-{scan_id}.pdf", "application/pdf")
    else:
        st.caption("Only a summary was saved for this scan.")
    opinion = st.radio("Was the result helpful?", FEEDBACK, index=None, horizontal=True)
    note = st.text_area(
        "Optional explanation · omit personal details", max_chars=500, key=f"note_{scan_id}"
    )
    if st.button("Save feedback", disabled=not opinion):
        feedback(scan_id, opinion, note)
        st.success("Saved locally. Feedback does not change the model.")
with st.expander("Manage local records"):
    selected = st.selectbox("Scan ID", df.id.tolist())
    if st.button("Delete selected scan"):
        delete(int(selected))
        st.rerun()
    confirm = st.checkbox("I understand this deletes all saved scans, including hidden rows.")
    if st.button("Clear all local history", disabled=not confirm):
        clear()
        st.rerun()

with st.expander("Local feedback review"):
    st.caption(
        "Compare against independent evidence. Exclude uncertain or duplicate feedback. Review never changes training labels."
    )
    queue = review_queue()
    if queue.empty:
        st.caption("No feedback yet.")
    else:
        st.dataframe(queue, hide_index=True)
        review_id = st.selectbox("Feedback scan ID", queue.scan_id.tolist())
        state = st.selectbox("Decision", ["Pending", "Reviewed", "Excluded"])
        if st.button("Record review"):
            review_feedback(int(review_id), state)
            st.rerun()
