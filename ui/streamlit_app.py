"""Cost dashboard.

    streamlit run ui/streamlit_app.py
Reads the gateway's analytics endpoints (SPEND_API_URL, default localhost:8000).
"""
from __future__ import annotations

import os

import requests
import streamlit as st

API = os.getenv("SPEND_API_URL", "http://localhost:8000")

st.set_page_config(page_title="LLM Spend Control Center", layout="wide")
st.title(" LLM Spend Control Center")

try:
    sav = requests.get(f"{API}/v1/analytics/savings", timeout=5).json()
    spend = requests.get(f"{API}/v1/analytics/spend", timeout=5).json()
except Exception:
    st.error(f"API not reachable at {API}")
    st.stop()

c = st.columns(4)
c[0].metric("Requests", sav["requests"])
c[1].metric("Saved vs all-strongest", f"${sav['saved_usd']:.4f}", f"{sav['saved_pct']}%")
c[2].metric("Blocked (over budget)", sav["blocked"])
c[3].metric("Routing misses", sav["routing_misses"])

st.subheader("Tier mix")
st.bar_chart(sav["tier_mix"])

col1, col2 = st.columns(2)
with col1:
    st.subheader("Spend by team")
    st.bar_chart(spend["by_team"])
with col2:
    st.subheader("Spend by model")
    st.bar_chart(spend["by_model"])

st.subheader("Try the gateway")
prompt = st.text_input("Prompt", "Extract the email from: a@b.com")
team = st.selectbox("Team", ["support", "growth", "research"])
if st.button("Send"):
    r = requests.post(f"{API}/v1/chat",
                      json={"prompt": prompt, "team": team, "feature": "reply_draft"})
    st.json(r.json())
