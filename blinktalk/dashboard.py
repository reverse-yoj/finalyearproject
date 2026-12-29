"""Module 4: nurse dashboard.   Run:  streamlit run blinktalk/dashboard.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import streamlit as st

from blinktalk.phrases import LANGUAGES, PhraseBook
from blinktalk.request_log import RequestLog


def prepare(rows: list[dict]) -> pd.DataFrame:
    data = pd.DataFrame(rows)
    data["created_at"] = pd.to_datetime(data["created_at"])
    data["acknowledged_at"] = pd.to_datetime(data["acknowledged_at"])
    data["response_seconds"] = (data["acknowledged_at"] - data["created_at"]).dt.total_seconds()
    data["urgent"] = data["urgent"].astype(bool)
    names = {t.id: t.text["en"] for t in PhraseBook().tiles}
    data["request"] = data["picks"].map(lambda p: " + ".join(names.get(i, i) for i in p.split(",")))
    data["language"] = data["language"].map(LANGUAGES)
    return data


def show_seconds(value) -> str:
    return "-" if pd.isna(value) else f"{value:.0f} s"


@st.fragment(run_every=3)
def page():
    rows = RequestLog().all()
    if not rows:
        st.info("No requests yet. Start BlinkTalk and make a selection.")
        return
    data = prepare(rows)
    patient = st.selectbox("Patient", ["All", *sorted(data["patient"].unique())])
    if patient != "All":
        data = data[data["patient"] == patient]
    urgent = data[data["urgent"]]
    waiting = urgent[urgent["acknowledged_at"].isna()]
    if len(waiting):
        for r in waiting.itertuples():
            st.error(f"WAITING: {r.patient}: {r.request}, since {r.created_at:%d %b %H:%M:%S}")
    else:
        st.success("No urgent requests waiting.")
    a, b, c, d = st.columns(4)
    a.metric("Requests", len(data))
    b.metric("Urgent", len(urgent))
    c.metric("Typical nurse response", show_seconds(urgent["response_seconds"].median()))
    d.metric("Typical time to make a request", show_seconds(data["compose_seconds"].median()))

    left, right = st.columns(2)
    needs = data["request"].str.split(" + ", regex=False).explode().value_counts()
    left.subheader("Most common needs")
    left.bar_chart(needs, horizontal=True, x_label="Times chosen", y_label="")
    right.subheader("Requests by hour of day")
    right.bar_chart(data["created_at"].dt.hour.value_counts().reindex(range(24), fill_value=0),
                    x_label="Hour", y_label="Requests")
    st.subheader("Request log")
    shown = data[["created_at", "patient", "request", "sentence", "language", "source", "urgent",
                  "response_seconds", "acknowledged_by", "telegram", "esp32", "repeats"]]
    st.dataframe(shown, hide_index=True)
    st.download_button("Download as CSV (for the report)", shown.to_csv(index=False).encode("utf-8-sig"),
                       "blinktalk_requests.csv", "text/csv")


st.set_page_config(page_title="BlinkTalk nurse dashboard", layout="wide")
st.title("BlinkTalk nurse dashboard")
page()
