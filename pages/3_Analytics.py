import pandas as pd
import plotly.express as px
import streamlit as st

from src.ui import setup, filtered, COLORS

setup("Analytics")
st.caption("Saved scan summaries only · UTC dates · Separate from model evaluation")
df = filtered()
scored = df.dropna(subset=["score"]).copy()
scored["score"] = pd.to_numeric(scored.score)
summary = {
    "Scans": len(df),
    "High + Critical": int(df.band.isin(["High", "Critical"]).sum()),
    "Suspicious": int((df.band == "Suspicious").sum()),
    "Low": int((df.band == "Low").sum()),
    "Unscored": len(df) - len(scored),
    "Mean points": f"{scored.score.mean():.1f}" if len(scored) else "—",
}
for col, (name, value) in zip(st.columns(len(summary)), summary.items()):
    col.metric(name, value)
st.caption("Mean points and score comparisons exclude Review and Insufficient information.")
a, b = st.columns(2)
counts = df.band.value_counts().rename_axis("Outcome").reset_index()
a.plotly_chart(
    px.pie(
        counts,
        names="Outcome",
        values="count",
        color="Outcome",
        color_discrete_map=COLORS,
        hole=0.65,
        title="All outcomes",
    )
)
trend = df.groupby([df.scanned_utc.str[:10].rename("Day"), "band"]).size().reset_index(name="Scans")
b.plotly_chart(
    px.line(
        trend,
        x="Day",
        y="Scans",
        color="band",
        markers=True,
        color_discrete_map=COLORS,
        title="Daily scans",
    )
)
names = df.indicators.str.split("|", regex=False).explode()
freq = names[names.ne("")].value_counts().rename_axis("Warning").reset_index()
if not freq.empty:
    a.plotly_chart(px.bar(freq, x="count", y="Warning", orientation="h", title="Common warnings"))
else:
    a.info("No warning indicators in this selection.")
if not scored.empty:
    b.plotly_chart(
        px.box(
            scored,
            x="band",
            y="score",
            points="all",
            color="band",
            color_discrete_map=COLORS,
            title="Scores by category",
        )
    )
else:
    b.info("No numeric scores in this selection.")
st.subheader("Recent scans")
st.dataframe(df.head(10), hide_index=True)
