import json
from pathlib import Path
from base64 import b64encode
from html import escape
import streamlit as st
from core import city, stops, home, identity

colors = ["#2159ef","#8b42db","#d5700a","#008c84"]
icons = {
    "logo":"M3 6l9-4 9 4-9 5z M3 11l9 5 9-5 M3 16l9 5 9-5",
    "clock":"M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M12 6v6l4 2",
    "route":"M7 5h10a4 4 0 0 1 0 8H7a3 3 0 0 0 0 6h10 M7 5a2 2 0 1 1-4 0 2 2 0 1 1 4 0 M21 19a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
    "shield":"M12 2l9 4v6c0 5-5 9-9 10-4-1-9-5-9-10V6z M12 7v5 M12 16v.1",
    "risk":"M3 19v-6h4v6z M10 19V9h4v10z M17 19V4h4v15z",
    "map":"M2 5l7-3 6 3 7-3v17l-7 3-6-3-7 3z M9 2v17 M15 5v17",
    "box":"M3 7l9-5 9 5v10l-9 5-9-5z M3 7l9 5 9-5 M12 12v10 M7 4.8l9 5",
    "spark":"M10 3l2.5 7L19 13l-6.5 2.5L10 22l-2.5-6.5L1 13l6.5-3z M19 1v6 M16 4h6"
}


def icon(name,size=20,color='#315beb'):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.85"><path d="{icons[name]}"/></svg>'


    src = b64encode(svg.encode()).decode()
    return f'<img alt="" width="{size}" height="{size}" src="data:image/svg+xml;base64,{src}">'


def title(name,text,badge):
    st.html(f'<div class="between"><div class="titleRow row">{icon(name)}{text}</div><span class="pill">{badge}</span></div>')


def summary(day,prob):
    a,b,c = day["metrics"]
    total = len(day["rows"])+len(day["pending"])
    num = sum(r["status"]=="On time" for r in day["rows"])
    cards = [
        ("clock","On-time rate",f"{a:.1f}%",f"{num} of {total} parcels","#068662","#e3f7ee"),
        ("route","Travel cost",f"{b:,.1f}","Total movement units","#315beb","#e8eeff"),
        ("shield","Interceptions",c,"Rival encounters lost","#cb3656","#ffe9ee"),
        ("risk","Delay risk",f"{prob:.1%}","Given current weather & traffic","#af6505","#fff2d9")]
    html = ""
    for key,label,val,note,fg,bg in cards:
        html += f'<div class="stat"><div class="metricTop">{label}<span class="tile" style="background:{bg};color:{fg}">{icon(key,18,fg)}</span></div><div class="val">{val}</div><div class="hint">{note}</div></div>'
    st.html('<div class="summary">'+html+'</div>')


def schedule(rows):
    lines = ""
    for r in rows:
        status = r["status"]
        style = "green" if status=="On time" else "gold" if status.startswith("Late") else "red"
        van = r["van"]
        lines += f"""<tr><td><b>#{r['parcel']:03}</b></td><td>{r['slot']:02}</td>
        <td><i class="dot" style="background:{colors[van-1]}"></i>V{van}</td>
        <td>{r['stop']}</td><td>{escape(r['kind'].title())}</td>
        <td><span class="tag {style}">{escape(status)}</span></td></tr>"""
    if not lines:
        st.info("No parcels match these filters.")
        return
    st.html(f"""<div class="listwrap"><table class="orders"><thead><tr>
    <th>Parcel</th><th>Slot</th><th>Van</th><th>Stop</th><th>Class</th><th>Status</th>
    </tr></thead><tbody>{lines}</tbody></table></div><div class="stamp">{escape(identity)}</div>""")


def draw(traces,heat,risks,key="fleet",decisions=None):
    if not traces:
        st.info("No journeys in this slot.")
        return
    grid = [[int(k) for k in row] for row in city.grid]
    data = dict(decisions=decisions,grid=grid, heat=heat, stops=[home]+stops, colors=colors,
                risk=[[float(risks.get((r,c),0)) for c in range(len(row))]
                      for r,row in enumerate(grid)],
                tracks=[dict(v=v, frames=[[p,q] for p,q,_ in track]) for v,track in traces])
    limit = max(len(t)-1 for _,t in traces)
    start = min(4,limit) if key=="fleet" else 0
    if decisions or any(track[0][1] for _,track in traces):
        start = 0
    labels = [(f"Van {v}",colors[v-1]) for v in sorted({v for v,_ in traces})]
    labels += [("D · Depot","#03665d"),("1–5 · Stops","#192b46"),("R · Blocker","#d12951")]
    keys = [("≤30%","#abe5d2"),("31–50%","#fbd486"),(">50%","#f49982")] if heat else [("Road","#c2cfde"),("Grass","#93d1ac"),("Mud","#ead1aa"),("Ford","#70c9ef")]
    def legend(items):
        return "".join(f'<span><i class="dot" style="background:{color}"></i>{name}</span>' for name,color in items)
    html = f"""<div id="route-{key}" class="cityReplay">
    <div class="mapCanvas">
      <canvas aria-label="Interactive city routes. Drag to rotate the city."></canvas>
      <div class="cityModes"><button aria-pressed="true">3D</button><button aria-pressed="false">2D</button></div>
      <div class="cityTools"><button title="Zoom in">+</button><button title="Zoom out">−</button><button title="Reset camera">↺</button><button title="Full screen">⛶</button></div>
      <div class="cityHint">Drag to rotate</div><span class="cellDetail" hidden></span>
    </div>
    <div class="rivalFeed" hidden><span role="status"></span><button hidden>Jump to interception</button></div>
    <div class="replay"><button aria-label="Play replay">▶</button><input type="range" min="0" max="{limit}" value="{start}" aria-label="Replay move"><output>Move {start} / {limit}</output></div>
    <div class="legend">{legend(labels)}</div><div class="keys">{legend(keys+[("Blocked","#637896")])}</div><div class="stamp">{escape(identity)}</div></div>"""
    # Only solver decisions, grid data, simulated coordinates and internal IDs enter the script.
    script = Path(__file__).with_name("city.js").read_text(encoding="utf8")
    payload = json.dumps(data,default=int,separators=(",",":"))
    st.html(html+f'<script>({script})(document.getElementById("route-{key}"),{payload})</script>',
            unsafe_allow_javascript=True)