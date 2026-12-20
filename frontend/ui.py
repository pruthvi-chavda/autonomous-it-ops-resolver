import requests
import streamlit as st

API_BASE_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="Autonomous IT Ops Resolver", layout="wide")
st.title("Autonomous IT Ops Resolver")
st.caption("LangGraph Deterministic Diagnostics & Human-in-the-Loop Remediation")


def fetch_health() -> dict | None:
    try:
        resp = requests.get(f"{API_BASE_URL}/health", timeout=5)
        resp.raise_for_status()
        return resp.json()
    except Exception:
        return None


health = fetch_health()
if health and health.get("qdrant_connected"):
    st.success(
        f"Qdrant Online • {health['indexed_points']} chunks in `{health['collection_name']}`"
    )
else:
    st.error("FastAPI / Qdrant Offline. Start `uvicorn api.app:app` first.")

# Initialize all session state keys upfront
for key, default in {
    "ticket_id": "",
    "ticket_text": "",
    "thread_id": "",
    "ticket_payload": {},
    "decision": None,
    "final_response": {},
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

col1, col2 = st.columns([1, 1])

with col1:
    st.text_input(
        "Ticket ID",
        placeholder="Enter valid ticket ID (e.g., INC-1001)",
        key="ticket_id",
        max_chars=16,
    )

with col2:
    st.text_area(
        "Describe the incident",
        placeholder="Describe the incident...",
        height=200,
        max_chars=1000,
        key="ticket_text",
    )

if st.button("Submit Ticket", type="primary"):
    ticket_id = st.session_state.ticket_id.strip()
    ticket_text = st.session_state.ticket_text.strip()

    if not ticket_id or not ticket_text:
        st.warning("Please enter both ticket ID and incident description.")
    else:
        payload = {"ticket_id": ticket_id, "ticket_text": ticket_text}
        try:
            with st.spinner("Running diagnostics..."):
                response = requests.post(
                    f"{API_BASE_URL}/tickets/resolve",
                    json=payload,
                    timeout=40,
                )
                response.raise_for_status()
                ticket_payload = response.json()

            # Save new ticket state and reset previous HITL decision/result
            st.session_state.ticket_payload = ticket_payload
            st.session_state.thread_id = ticket_payload.get("thread_id", "")
            st.session_state.decision = None
            st.session_state.final_response = {}
        except requests.exceptions.RequestException as e:
            st.error(f"API Error: {e}")

st.divider()

if st.session_state.ticket_payload:
    st.success("Ticket processed.")

col3, col4 = st.columns([1, 1])

with col3:
    st.subheader("Ticket Details")
    if st.session_state.ticket_payload:
        st.write(f"**Ticket ID:** {st.session_state.ticket_id.strip()}")
        st.write(f"**Thread ID:** {st.session_state.thread_id}")
        st.write(f"**Ticket Text:** {st.session_state.ticket_text.strip()}")
    else:
        st.info("API response will appear here.")

with col4:
    st.subheader("Ticket Status & Proposed Action")
    if st.session_state.ticket_payload:
        for key, value in st.session_state.ticket_payload.items():
            st.write(f"**{key.replace('_', ' ').title()}:** {value}")

st.divider()

if st.session_state.ticket_payload:
    status = st.session_state.ticket_payload.get("status")

    if status == "completed":
        st.success(st.session_state.ticket_payload.get("final_resolution", "Completed."))

    elif status == "awaiting_approval":
        st.subheader("Approval Required For Further Actions")
        thread_id = st.session_state.thread_id

        col5, col6 = st.columns(2)

        with col5:
            if st.button(
                "Approve",
                disabled=st.session_state.decision is not None,
                use_container_width=True,
            ):
                try:
                    with st.spinner("Executing approved action..."):
                        resp = requests.post(
                            f"{API_BASE_URL}/tickets/{thread_id}/approve",
                            json={"decision": "approved"},
                            timeout=40,
                        )
                        resp.raise_for_status()
                    st.session_state.decision = "approved"
                    st.session_state.final_response = resp.json()
                    st.rerun()
                except requests.exceptions.RequestException as e:
                    st.error(f"Approval API Error: {e}")

        with col6:
            if st.button(
                "Reject",
                disabled=st.session_state.decision is not None,
                use_container_width=True,
            ):
                try:
                    with st.spinner("Recording rejection..."):
                        resp = requests.post(
                            f"{API_BASE_URL}/tickets/{thread_id}/approve",
                            json={"decision": "rejected"},
                            timeout=40,
                        )
                        resp.raise_for_status()
                    st.session_state.decision = "rejected"
                    st.session_state.final_response = resp.json()
                    st.rerun()
                except requests.exceptions.RequestException as e:
                    st.error(f"Rejection API Error: {e}")

if st.session_state.final_response:
    st.divider()
    st.subheader("Final Execution Result")
    for key, value in st.session_state.final_response.items():
        st.write(f"**{key.replace('_', ' ').title()}:** {value}")