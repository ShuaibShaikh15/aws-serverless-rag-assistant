import uuid, requests, streamlit as st

API = "https://dqi7wlgvgg.execute-api.us-east-1.amazonaws.com/chat"

st.set_page_config(page_title="Company Docs Assistant")
st.title("Company Docs Assistant")

if "sid" not in st.session_state:
    st.session_state.sid = str(uuid.uuid4())
    st.session_state.msgs = []

for m in st.session_state.msgs:
    st.chat_message(m["role"]).write(m["text"])

if q := st.chat_input("Ask about finance, HR or IT policies"):
    st.chat_message("user").write(q)
    st.session_state.msgs.append({"role": "user", "text": q})
    try:
        r = requests.post(API, json={"question": q, "session_id": st.session_state.sid}, timeout=30)
        r.raise_for_status()
        data = r.json()
        ans = data["answer"]
        st.chat_message("assistant").write(ans)
        st.caption(f"latency {data['latency_ms']} ms · session {st.session_state.sid[:8]}")
    except Exception as e:
        ans = f"Error: {e}"
        st.chat_message("assistant").write(ans)
    st.session_state.msgs.append({"role": "assistant", "text": ans})