"""Fleetline chat. A random browser key separates local SQLite conversations."""
import json
import time
import re
import sqlite3
from contextlib import closing
from uuid import uuid4
import streamlit as st
from conversation import answer
from dashboard_views import title, draw, schedule
from risk import surface
from core import cfg
from day import settings

browser_key = st.components.v2.component("fleetline_profile",js="""
export default function({setStateValue, parentElement}) {
  if(parentElement.fleetlineReady) return;
  parentElement.fleetlineReady="1";
  try {
    const name="fleetline.profile.v1";
    let token=localStorage.getItem(name);
    if(!token){token=crypto.randomUUID();localStorage.setItem(name,token)}
    setStateValue("token",token);
  } catch {setStateValue("token","session")}
}
""")


def history_db(owner, sql, args=()):
    with closing(sqlite3.connect("fleetline_chats.sqlite3")) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS operations(owner TEXT PRIMARY KEY, body TEXT)")
        db.execute("""CREATE TABLE IF NOT EXISTS turns(
                    id INTEGER PRIMARY KEY, owner TEXT, thread TEXT, body TEXT)""")
        return db.execute(sql,(owner,*args)).fetchall()


def load_controls():
    """Apply a successful command before Streamlit constructs any sidebar widgets."""
    profile = browser_key(key="browser_profile",default={"token":""},on_token_change=lambda:None)
    token = profile.token or ""
    owner = token if re.fullmatch("[a-f0-9-]{36}",token) else None
    state = st.session_state
    update = state.pop("next_controls",None)
    if owner and state.get("loaded_owner")!=owner:
        state.loaded_owner = owner
        saved = history_db(owner,"SELECT body FROM operations WHERE owner=?")
        if saved and not update:
            update = json.loads(saved[0][0])
    if update:
        state.update(sim_day=update["seed"],routing=update["mode"],rain=bool(update["rain"]),
                     rush=bool(update["rush"]),wind=update["prob"],priority=update["priority"],
                     disruptions=[cfg["events"][i] for i in update["events"]])
        state["filter_status"]="All statuses"
        state["filter_van"]=0
        state.pop("replay_slot",None)
    return owner


def persist_controls(owner,day):
    saved = settings(day)
    saved.pop("force_rival")  # The teaching override lasts only for this session.
    body = json.dumps(saved)
    if owner and st.session_state.get("saved_controls")!=(owner,body):
        history_db(owner,"INSERT OR REPLACE INTO operations(owner,body) VALUES (?,?)",(body,))
        st.session_state.saved_controls = (owner,body)


def get_threads(owner):
    if not owner:
        return st.session_state.setdefault("temporary_chats",{})
    threads = {}
    for key,body in history_db(owner,"SELECT thread,body FROM turns WHERE owner=? ORDER BY id"):
        threads.setdefault(key,[]).append(json.loads(body))
    return threads


def save(owner,key,turn):
    if owner:
        history_db(owner,"INSERT INTO turns(owner,thread,body) VALUES (?,?,?)",
                   (key,json.dumps(turn)))
    else:
        st.session_state.temporary_chats.setdefault(key,[]).append(turn)


def remove(owner,key):
    if owner:
        history_db(owner,"DELETE FROM turns WHERE owner=? AND thread=?",(key,))
    else:
        st.session_state.temporary_chats.pop(key,None)
    st.session_state.thread = None


def display(turn,i):
    with st.chat_message("user"):
        st.text(turn["question"])
    with st.chat_message("assistant",avatar=":material/auto_awesome:"):
        st.text(turn["reply"])
        if "path" in turn:
            ctx = turn["context"]
            with st.expander("View route and replay"):
                draw([(1,[(tuple(p),None,0) for p in turn["path"]])],False,
                     surface(ctx["rain"],ctx["rush"]),f"chat-{i}")
        if "rows" in turn:
            with st.expander(f"View schedule · {len(turn['rows'])} parcels"):
                schedule(turn["rows"])
        if "call" in turn:
            with st.expander("Tool details"):
                if turn["proposal"]!=turn["call"]:
                    st.caption("Qwen’s initial suggestion was rejected. The dispatcher used the verified request.")
                    st.code(turn["proposal"],language=None)
                st.caption("Executed locally")
                st.code(turn["call"],language=None)


def chat_panel(day,owner):
    threads = get_threads(owner)
    state = st.session_state
    state.setdefault("thread",None)
    if state.thread not in threads:
        state.thread = None
    key = state.thread
    turns = threads.get(key,[])
    main,archive = st.columns([3.4,1.25],gap="medium")
    with main:
        title("spark","AI dispatcher","Qwen 2.5 · Offline")
        st.caption("Commands update Operations. Ask for a route or a risk estimate to preview it. Saved replies show past results.")
        feed = st.container(height=425,border=False,autoscroll=True,key="transcript")
        with feed:
            if not turns:
                st.html("""<div class="welcome"><div class="welcomeIcon">✦</div>
                <strong>How can I help with deliveries?</strong>
                <p>Type a question below. I can plan a route, simulate a day, check delay risk or reschedule the fleet.</p>
                <small>Try “Deliver stop 3 first” or “Simulate day 5”.</small></div>""")
            for i,turn in enumerate(turns):
                display(turn,i)
        message = st.chat_input("Message Fleetline…",max_chars=600,key="dispatcher_message")
        if message and message.strip():
            with feed:
                with st.chat_message("user"):
                    st.text(message)
                try:
                    with st.spinner("Qwen is working locally…"):
                        result = answer(message,turns,day)
                except (ValueError,RuntimeError,OSError,ImportError) as error:
                    result = {"reply":f"I couldn’t complete that request. {error}"}
                result["time"] = time.time()
                result["question"] = message
                key = key or uuid4().hex
                save(owner,key,result)
                state.thread = key
                if "operations" in result:
                    state.next_controls = result["operations"]
                    state.focus_slot = result.get("focus")
            st.rerun()
    with archive:
        st.button("New chat",icon=":material/add:",key="new_thread",type="primary",
                  on_click=lambda:state.update(thread=None),width="stretch")
        st.markdown("**Chat history**")
        if owner:
            st.caption("Saved on this computer for this browser profile.")
        else:
            st.caption("Session history only.")
        with st.container(height=265,border=False):
            if not threads:
                st.caption("Your conversations will appear here.")
            recent = sorted(threads,key=lambda k:threads[k][-1].get("time",0),reverse=True)
            for item in recent:
                name = threads[item][0]["question"].strip().replace("\n"," ")
                label = name[:35]+("…" if len(name)>35 else "")
                label = re.sub(r"([\\*_~\[\]<>$])",r"\\\1",label)
                st.button(label,key="open_"+item,width="stretch",
                          type="secondary" if item==key else "tertiary",
                          on_click=lambda value=item:state.update(thread=value))
        if turns:
            with st.popover("Delete chat",icon=":material/delete:"):
                st.write("Delete this conversation and its saved results?")
                st.button("Delete permanently",key="remove_chat",on_click=remove,args=(owner,key))


