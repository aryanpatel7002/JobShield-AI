import pandas as pd
import plotly.express as px
import streamlit as st

from src.ui import setup
from src.predict import load_model

setup("Model Performance")
loaded = load_model()
if not loaded:
    st.info("From the project folder, run these commands and restart the app. Only use the original dataset and trusted local artifacts.")
    st.code("python -m src.prepare_data --download\npython -m src.train_model")
    st.stop()
m = loaded[1]
test = m["test"]
st.subheader(m["model"])
st.caption(f'Trained {m["trained"][:10]} UTC · {m["rows"]:,} raw records · {m["retained"]:,} retained · decision threshold {m["threshold"]:.4f}')
st.write(f'Original labels · {m["fraudulent"]:,} fraudulent / {m["rows"]-m["fraudulent"]:,} legitimate')
st.table(pd.DataFrame(m["splits"], index=["Postings","Fraud cases"]).T)
st.subheader("Held-out test results")
keys = ["accuracy","precision","recall","f1","ap","auc"]
for col, key in zip(st.columns(6), keys):
    col.metric(key.upper(), f"{test[key]:.1%}")
(tn,fp),(fn,tp) = test["matrix"]
st.caption(f"False positive rate {fp/(fp+tn):.2%} · False negative rate {fn/(tp+fn):.2%} · Average precision is reported as AP.")
a,b = st.columns(2)
a.plotly_chart(px.imshow(test["matrix"], x=["Ordinary","Fraud"], y=["Ordinary","Fraud"],
                         labels=dict(x="Predicted", y="Actual"), text_auto=True,
                         color_continuous_scale="Blues", title="Confusion matrix"))
b.plotly_chart(px.line(pd.DataFrame(test["curve"]), x="recall", y="precision",
                       title="Precision and recall"))
st.subheader("Validation comparison")
st.dataframe(pd.DataFrame(m["comparison"]).T[keys + ["threshold"]].astype(float).round(4))
st.write("Accuracy counts all correct predictions. Precision asks how many flagged postings were labeled fraud. Recall asks how many fraud cases were caught. F1 balances precision and recall.")
st.write("AP summarizes precision across recall levels. ROC-AUC measures how well scores rank fraud above ordinary cases. Lowering a cutoff can catch more cases and increase false alarms.")
st.caption("Only the selected classifier was tested. These metrics exclude rules. Historical data may miss current Indian scams and PDF language.")
