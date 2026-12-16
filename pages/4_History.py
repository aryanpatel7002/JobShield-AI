import streamlit as st

from src.database import clear, delete
from src.ui import setup, filtered

setup("Scan History")
df = filtered()
st.dataframe(df, hide_index=True, width="stretch")
st.download_button("Export filtered CSV", df.to_csv(index=False), "history.csv", "text/csv")
with st.expander("Manage local records"):
    selected = st.selectbox("Scan ID", df.id.tolist())
    if st.button("Delete selected scan"):
        delete(int(selected))
        st.rerun()
    confirm = st.checkbox("I understand this deletes all saved scans, including hidden rows.")
    if st.button("Clear all local history", disabled=not confirm):
        clear()
        st.rerun()
