"""Auto-refreshing local inspection dashboard backed by the FastAPI service."""
from __future__ import annotations

import os
import requests
import pandas as pd
import streamlit as st
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="EdgeVision-QC", page_icon="🔎", layout="wide")
st_autorefresh(interval=5000, key="edgevision-refresh")
st.title("EdgeVision-QC | Edge Inspection Monitor")
st.error("SIMULATED ACADEMIC PROTOTYPE — synthetic frames only. Not an NVIDIA product, production quality-release system, or safety-rated inspection tool.")
st.caption("ONNX inference is simulated on the host CPU with an artificial edge delay. No Jetson hardware is used.")
api = os.getenv("API_URL", "http://localhost:8000")
try:
    metrics = requests.get(api + "/metrics", timeout=3).json()
    events = requests.get(api + "/defects", timeout=3).json()
    summaries = requests.get(api + "/summary", timeout=3).json()
    a, b, c, d, e = st.columns(5)
    a.metric("Frames inspected", metrics["frames_inspected"])
    b.metric("Defect events", metrics["defects_found"])
    c.metric("Defect event rate", f"{metrics['defect_rate']:.1%}" if metrics["defect_rate"] is not None else "Waiting for summary")
    d.metric("Event-only bandwidth saved*", f"{metrics['bandwidth_saved_percent']:.1f}%")
    e.metric("Mean inference", f"{metrics['average_latency_ms']:.2f} ms")
    left, right = st.columns([1, 2])
    with left:
        st.subheader("Defect classes")
        if events:
            st.bar_chart(pd.Series([e["defect_class"] for e in events]).value_counts())
        else: st.info("No defect events yet. Camera frames are processed locally.")
        st.subheader("Camera summaries")
        st.dataframe(pd.DataFrame(summaries), use_container_width=True, hide_index=True)
    with right:
        st.subheader("Live defect feed")
        if events:
            for event in events[:12]:
                with st.container(border=True):
                    col1, col2 = st.columns([1, 3])
                    image_response = requests.get(api + event["thumbnail_url"], timeout=3)
                    image_response.raise_for_status()
                    col1.image(image_response.content, caption=event["camera_id"], use_container_width=True)
                    col2.markdown(f"**{event['defect_class']}** · {event['confidence']:.1%} confidence · {event['inference_ms']:.1f} ms")
                    col2.caption(f"Line {event['line_id']} · {event['created_at']}")
        else: st.info("Waiting for the first confirmed defect event…")
    st.caption("*Bandwidth estimate uses summarized source-frame/event payload bytes recorded by the demo; it excludes transport headers and is not a production benchmark. Dashboard refreshes every five seconds.")
except requests.RequestException as exc:
    st.error(f"API unavailable: {exc}")

