import streamlit as st

from src.database import clear, delete, feedback, saved_pdf, FEEDBACK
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
    if st.button("Save feedback", disabled=not opinion):
        feedback(scan_id, opinion)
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
