import json
from pathlib import Path
import streamlit as st
from config.team_config import MEMBERS
from core import cfg,meta,slip,identity
from risk import surface,exact
from day import simulate
from rival import blocker_demo
from chat_ui import chat_panel, load_controls, persist_controls
from dashboard_views import icon,summary,schedule,title,draw

st.set_page_config(page_title="Fleetline · Delivery control tower",layout="wide")
st.html(Path("dashboard.css"))
modes = {"C2":"Risk-aware fleet","C1":"Scheduled fleet","C0":"OEL baseline"}
owner = load_controls()
state = st.session_state
for name,value in dict(sim_day=1,routing="C2",rain=True,rush=True,wind=slip,priority=0,disruptions=[]).items():
    state.setdefault(name,value)


def clear_priority():
    state.priority = 0


with st.sidebar:
    st.html(f'<div class="brand"><i>{icon("logo",25,"white")}</i>Fleetline</div><div class="section eyebrow">Simulation settings</div>')
    seed = st.number_input("Simulation day",1,30,key="sim_day",on_change=clear_priority)
    mode = st.selectbox("Routing strategy",list(modes),format_func=lambda x:f"{x} · {modes[x]}",key="routing")
    if mode=="C0":
        state.priority = 0
        state.disruptions = []
    priority = st.selectbox("Priority stop",range(6),format_func=lambda v:f"Stop {v} first" if v else "Standard order",key="priority",disabled=mode=="C0")
    st.html('<div class="section eyebrow">Road conditions</div>')
    rain = st.toggle("Rain",key="rain")
    rush = st.toggle("Rush hour",key="rush")
    drift = st.slider("Wind slip probability",0.,.5,step=.01,key="wind")
    st.html('<div class="section eyebrow">Disruptions</div>')
    if mode!="C0":
        events = st.multiselect("Disruptions",cfg["events"],placeholder="Choose events",label_visibility="collapsed",key="disruptions")
        st.caption("Slot 3 · Rush parcel  \nSlot 5 · Depot outage  \nSlot 6 · Vehicle breakdown")
    else:
        events = []
        st.caption("Select C1 or C2 to reschedule after a disruption.")
    force = st.toggle("Force Rival Encounter",key="force_rival",
                      help="Add a Blocker to the first leg of every trip for this session.")
    st.html('<div class="section eyebrow">CS-370 · Project team</div><div class="roster">'+
            "".join(f'<div class="between">{name}<span>{cms}</span></div>' for name,cms in MEMBERS)+'</div>')


@st.cache_data(show_spinner="Planning deliveries…")
def run(seed,mode,rain,rush,drift,events,priority,force):
    return simulate(seed,mode,sorted(cfg["events"].index(e) for e in events),prob=drift,rain=rain,rush=rush,priority=priority,force_rival=force)


st.html(f"""<div class="between"><div><div class="hero">Delivery control tower</div>
<div class="sub">Day {seed:02} &nbsp; / &nbsp; {modes[mode]} &nbsp; / &nbsp; {cfg['fleet']} vehicles &nbsp; / &nbsp; {cfg['slots']} time slots</div></div>
<div class="headerPill pill">{icon('map',16)} City {meta['instance_id']}</div></div>""")
day = run(seed,mode,rain,rush,drift,events,priority,force)
persist_controls(owner,day)
risks = surface(int(rain),int(rush))
if force:
    st.warning("Forced encounters active · Every trip starts with a Blocker. Saved experiments are unchanged.")
summary(day,exact(Rain=int(rain),Rush=int(rush)))
ops,chat,lab,duel = st.tabs(["Operations","AI dispatcher","Experiments","Minimax vs Blocker"],key="tower_tabs")
with ops:
    if priority:
        st.caption(f"Priority · Stop {priority} first in each eligible slot. Select Standard order in the sidebar to clear.")
    if day["log"]:
        for msg in day["log"]:
            st.info(msg)
    if day["pending"]:
        st.warning("Held parcels · "+", ".join(f"#{p:03}" for p in day["pending"]))
    left,right = st.columns([1,1.12],gap="medium")
    with left,st.container(key="mapbox"):
        title("map","Route replay","25 × 25 grid")
        slots = sorted({r["slot"] for r in day["rows"]})
        if slots:
            a,b = st.columns([1.3,1],vertical_alignment="center")
            focus = state.pop("focus_slot",None)
            if focus in slots:
                state.replay_slot = focus
            selected = a.selectbox("Departure slot",slots,format_func=lambda i:f"Slot {i:02}",label_visibility="collapsed",key="replay_slot")
            heat = b.toggle("Risk overlay")
            tracks = [(r["van"],r["trace"]) for r in day["rows"] if r["slot"]==selected and r["trace"]]
            draw(tracks,heat,risks)
        else:
            st.info("No scheduled departures.")
    with right,st.container(key="manifest"):
        title("box","Delivery schedule",f"{len(day['rows'])} parcels")
        a,b = st.columns(2)
        status = a.selectbox("Delivery status",["All statuses"]+sorted({r["status"] for r in day["rows"]}),label_visibility="collapsed",key="filter_status")
        van = b.selectbox("Vehicle",range(cfg["fleet"]+1),format_func=lambda v:f"Van {v}" if v else "All vehicles",label_visibility="collapsed",key="filter_van")
        rows = [r for r in day["rows"] if (not van or r["van"]==van) and (status=="All statuses" or r["status"]==status)]
        schedule(rows)
        with st.expander(f"Detailed manifest · {len(rows)} rows"):
            st.caption(identity)
            st.dataframe([{k:v for k,v in r.items() if k!="trace"} for r in rows],hide_index=True)
            st.caption("Shared leg costs appear once. The last parcel of a trip includes the return cost.")
with duel,st.container(border=True):
    left,right = st.columns([1.7,1],gap="large")
    with right:
        title("shield","Minimax vs Blocker","Task 1")
        st.caption("Independent demo · Depot to stop 4 · Fixed 16% wind slip. Sidebar settings and daily totals stay separate.")
        scenario = st.radio("Choose an encounter",[9,4],format_func=lambda n:
                            "Interception" if n==9 else "Successful delivery",horizontal=True)
        game,moves = blocker_demo(scenario)
        st.markdown("**How the van chooses**")
        st.write("A* guides the van. Within five grid steps of the Blocker, Minimax looks ahead five turns, alternating between the van and its rival. Alpha-Beta skips branches that cannot improve the decision.")
        st.write("Use the slider to inspect a move. Compare the planned cell with the next position to spot wind drift.")
        st.caption(f"Seed {scenario} · {len(moves)} moves · {sum(bool(m['nodes']) for m in moves)} Minimax decisions · {game['replans']} wind replans")
    with left:
        draw([(1,game["trace"])],False,{},key="duel",decisions=moves)
with chat,st.container(key="dispatch"):
    chat_panel(day,owner)
with lab,st.container(key="results"):
    if Path("results.json").exists():
        data = json.loads(Path("results.json").read_text(encoding="utf8"))
        title("risk","Ten-day comparison","Saved experiment")
        st.caption("Mean on-time delivery rate across ten simulated days. Sidebar controls only affect the current simulation.")
        for code,values in data["summary"].items():
            rate = values[0][0]
            st.html(f'<div class="between"><b>{code} · {modes[code]}</b><b>{rate:.1f}%</b></div><div class="bar"><div style="width:{rate}%"></div></div>')
        st.caption(identity+" · Mean [95% confidence interval]")
        st.dataframe([dict(Mode=m,**{k:f"{v[0]} [{v[1]}, {v[2]}]" for k,v in zip(["On time %","Cost","Intercepts"],row)}) for m,row in data["summary"].items()],hide_index=True)
        if Path("report.pdf").exists():
            st.download_button("Download report",Path("report.pdf").read_bytes(),"report.pdf",type="primary")
        with st.expander("Experiment data"):
            st.json(data,expanded=False)
    else:
        st.info("Run python run_all.py to generate results.")
st.caption(identity)


