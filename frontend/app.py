import os
import json
import hmac
import secrets
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv
from client import ArifClient, ClientError

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
st.set_page_config(page_title="ArifGPT | AI Studio", page_icon="✦", layout="wide", initial_sidebar_state="expanded")

# Original styling: navy canvas, teal accent, restrained UI; no external image assets.
st.markdown("""
<style>
.block-container {max-width: 960px; padding-top: 2.4rem; padding-bottom: 5rem;}
[data-testid="stSidebar"] {border-right: 1px solid rgba(117,157,180,.16);}
[data-testid="stChatMessage"] {border:1px solid rgba(117,157,180,.18);border-radius:16px;padding:1.1rem;margin-bottom:.7rem;}
[data-testid="stChatInput"] {border-radius:14px;}
div.stButton > button {border-radius:10px;}
.stCaption {letter-spacing:.015em;}
</style>
""", unsafe_allow_html=True)

def config(name, default=""):
    try:
        value = st.secrets.get(name)
        if value is not None: return str(value)
    except (FileNotFoundError, KeyError):
        pass
    return os.getenv(name,default)

api_url = config("ARIFGPT_API_URL","http://127.0.0.1:8000")
api_key = config("ARIFGPT_API_KEY")
access_code = config("ARIFGPT_ACCESS_CODE")
# Fail closed for hosted instances: an access code is required unless backend is loopback.
from urllib.parse import urlparse
parsed_url = urlparse(api_url)
local_backend = parsed_url.hostname in {"127.0.0.1","localhost","api"}
if not parsed_url.hostname or parsed_url.scheme not in {"http","https"} or (not local_backend and parsed_url.scheme != "https"):
    st.error("Use a valid API URL (HTTPS required for remote deployments).")
    st.stop()
if not local_backend and not access_code:
    st.error("Hosted mode requires ARIFGPT_ACCESS_CODE in Streamlit secrets.")
    st.stop()
if access_code and not st.session_state.get("access_granted"):
    st.title("ArifGPT")
    st.caption("Private AI workspace")
    with st.form("access"):
        supplied = st.text_input("Access code",type="password")
        if st.form_submit_button("Open workspace",use_container_width=True):
            if hmac.compare_digest(supplied.encode(),access_code.encode()):
                st.session_state.access_granted = True
                st.rerun()
            else:
                st.error("Incorrect access code.")
    st.stop()
if not api_key:
    st.error("Set ARIFGPT_API_KEY in .env or Streamlit secrets, then restart.")
    st.stop()

if "workspace_token" not in st.session_state:
    st.session_state.workspace_token = secrets.token_urlsafe(32)
if "session_id" not in st.session_state:
    st.session_state.session_id = None
if "last_metrics" not in st.session_state:
    st.session_state.last_metrics = {}
client = ArifClient(api_url,api_key,st.session_state.workspace_token)

with st.sidebar:
    st.markdown("### ✦ ArifGPT")
    st.caption("Conversational AI · v1.0")
    if st.button("＋ New chat",type="primary",use_container_width=True):
        try:
            s = client.request("POST","/v1/sessions",json={})
            st.session_state.session_id = s["id"]
            st.session_state.pop("session_picker",None)
            st.rerun()
        except ClientError as e: st.error(str(e))
    st.markdown("##### Conversations")
    try:
        sessions = client.request("GET","/v1/sessions")
        metadata = client.request("GET","/v1/metadata")
    except ClientError as e:
        st.warning(str(e))
        st.caption("If hosted on Render, wait for the backend to wake up.")
        if st.button("Retry connection",use_container_width=True): st.rerun()
        st.stop()
    names = {s["id"]:s["title"] for s in sessions}
    ids = list(names)
    if ids:
        if st.session_state.session_id not in ids:
            st.session_state.session_id = ids[0]
        # Set widget state to the selected ID before rendering when programmatically changed.
        if st.session_state.get("session_picker") not in ids:
            st.session_state.session_picker = st.session_state.session_id
        def pick():
            st.session_state.session_id = st.session_state.session_picker
        st.selectbox("Choose a chat",ids,format_func=names.get,key="session_picker",
                     label_visibility="collapsed",on_change=pick)
    else:
        st.session_state.session_id = None
        st.caption("No saved chats yet.")
    with st.expander("Generation settings"):
        temperature = st.slider("Temperature",0.0,1.0,float(metadata["temperature"]),0.1)
        max_tokens = st.slider("Max output tokens",128,4096,int(metadata["max_tokens"]),128)
        streaming = st.toggle("Stream responses",value=True)
        st.caption(f"Context: latest {metadata['memory_max_turns']} turns including new turn.")
    with st.expander("Private workspace"):
        st.caption("Your workspace token is a private recovery key. Save it securely to reopen chats after refreshing or changing device.")
        st.code(st.session_state.workspace_token,language=None)
        token = st.text_input("Restore workspace token",type="password")
        if st.button("Restore workspace"):
            if 32 <= len(token) <= 128 and token.isascii():
                st.session_state.workspace_token = token
                st.session_state.session_id = None
                st.session_state.last_metrics = {}
                st.session_state.pop("session_picker",None)
                st.rerun()
            else: st.error("Use a valid 32–128 character token.")
        if st.button("Start separate workspace"):
            st.session_state.workspace_token = secrets.token_urlsafe(32)
            st.session_state.session_id = None
            st.session_state.last_metrics = {}
            st.session_state.pop("session_picker",None)
            st.rerun()
    st.divider()
    st.caption("Built by Arif Miah")
    st.link_button("Developer GitHub","https://github.com/arif-miah-ai",use_container_width=True)
    if access_code and st.button("Sign out"):
        st.session_state.clear()
        st.rerun()

sid = st.session_state.session_id
title = names.get(sid,"New conversation")
st.title("ArifGPT")
st.caption("Your bilingual AI workspace for learning, coding and everyday questions.")
col1,col2 = st.columns([4,1],vertical_alignment="center")
with col1:
    st.markdown(f"**Model:** `{metadata['model']}`")
with col2:
    if metadata["provider_configured"]: st.caption("🟢 API configured")
    else: st.caption("🟠 Key missing")
if not metadata["provider_configured"]:
    st.warning("Backend is online, but GROQ_API_KEY is not configured.")
history = []
if sid:
    try: history = client.request("GET",f"/v1/sessions/{sid}/messages")
    except ClientError as e:
        st.error(str(e))
        st.stop()
    with st.expander("Manage this conversation"):
        with st.form("rename"):
            new_title = st.text_input("Conversation title",title,max_chars=100)
            if st.form_submit_button("Rename"):
                try:
                    client.request("PATCH",f"/v1/sessions/{sid}",json={"title":new_title})
                    st.rerun()
                except ClientError as e: st.error(str(e))
        st.download_button("Export loaded messages (JSON)",json.dumps(history,ensure_ascii=False,indent=2),
                           file_name="arifgpt-chat.json",mime="application/json",use_container_width=True)
        confirm = st.checkbox("Confirm destructive action",key=f"confirm_{sid}")
        a,b = st.columns(2)
        with a:
            if st.button("Clear messages",disabled=not confirm,use_container_width=True):
                try:
                    client.request("DELETE",f"/v1/sessions/{sid}/messages")
                    st.session_state.last_metrics.pop(sid,None)
                    st.rerun()
                except ClientError as e: st.error(str(e))
        with b:
            if st.button("Delete conversation",disabled=not confirm,use_container_width=True):
                try:
                    client.request("DELETE",f"/v1/sessions/{sid}")
                    st.session_state.session_id = None
                    st.session_state.last_metrics.pop(sid,None)
                    st.session_state.pop("session_picker",None)
                    st.rerun()
                except ClientError as e: st.error(str(e))
    if len(history) == 200:
        st.caption("Showing the latest 200 messages.")
    for message in history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
pending = None
if not history:
    st.markdown("## What would you like to explore?")
    c1,c2=st.columns(2)
    with c1:
        if st.button("Explain machine learning",use_container_width=True): pending="Explain machine learning with a simple example."
        if st.button("Write a Python example",use_container_width=True): pending="Show a practical Python function and explain it."
    with c2:
        if st.button("বাংলায় AI শিখি",use_container_width=True): pending="বাংলায় Generative AI কী ব্যাখ্যা করো।"
        if st.button("Prepare for an interview",use_container_width=True): pending="Give me five AI engineer interview questions."
stats = st.session_state.last_metrics.get(sid)
if stats:
    with st.expander("Last response metrics"):
        cols = st.columns(3)
        cols[0].metric("Latency",f"{stats['latency_s']:.2f} s")
        cols[1].metric("TTFT",f"{stats['ttft_s']:.2f} s" if stats.get("ttft_s") is not None else "N/A")
        cols[2].metric("Total tokens",stats.get("total_tokens") if stats.get("total_tokens") is not None else "N/A")
        if stats.get("finish_reason") == "length": st.caption("Response reached the token limit and may be incomplete.")
message = st.chat_input("Ask anything in বাংলা or English…",max_chars=4000)
message = message or pending
if message:
    try:
        if not sid:
            created = client.request("POST","/v1/sessions",json={})
            sid = created["id"]
            st.session_state.session_id = sid
            st.session_state.pop("session_picker",None)
        with st.chat_message("user"): st.markdown(message)
        with st.chat_message("assistant"):
            if streaming:
                placeholder = st.empty()
                placeholder.markdown("Thinking…")
                text = ""
                result = None
                for event in client.stream(sid,message,temperature,max_tokens):
                    if event["type"] == "delta":
                        text += event["text"]
                        placeholder.markdown(text+" ▌")
                    elif event["type"] == "done":
                        result = event
                        placeholder.markdown(event["answer"])
                if result is None: raise ClientError("No confirmation received; reload history.")
            else:
                with st.spinner("Generating response…"):
                    result = client.request("POST","/v1/chat",
                        json={"session_id":sid,"message":message,"temperature":temperature,"max_tokens":max_tokens})
                st.markdown(result["answer"])
            st.session_state.last_metrics[sid] = {k:v for k,v in result.items() if k!="answer"}
        st.rerun()
    except ClientError as e:
        st.error(str(e))
        st.caption("Unconfirmed responses are not shown as saved. Reload chat history before retrying.")
