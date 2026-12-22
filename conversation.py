"""Local dialogue and grounded delivery answers. The model never executes code."""
import re
from core import cfg, stops, road
from dispatcher import LOCK, model, propose, execute, validate
from risk import surface, exact
from day import settings


def talk(text, turns, day):
    """Use a token-bounded recent conversation with Qwen's ChatML template."""
    def message(role, body):
        return f"<|im_start|>{role}\n{body.replace('<|','< |')}<|im_end|>\n"

    system = (
        "You are Fleetline's friendly delivery assistant. Answer briefly in plain English. "
        "Use only the facts supplied for simulation questions. Never pretend to run tools. "
        "You can explain A* routing, Minimax, scheduling and delay risk. "
        "This offline simulation has 4 vans, 5 stops and 31 daily parcels. "
        "Users can ask for a route to stop 1-5, simulate day 1-30, ask delay risk or "
        "reschedule for a depot outage, a vehicle breakdown or a rush parcel. "
        f"Operations shows day {day['seed']} with {day['metrics'][0]:.1f}% on time. "
        "When data is missing, ask for clarification. No live orders or tracking."
    )
    with LOCK:
        llm = model()
        def size(body):
            return len(llm.tokenize(body.encode(), special=True))
        prompt = message("system",system)
        suffix = message("user",text)+"<|im_start|>assistant\n"
        history = ""
        budget = llm.n_ctx()-170-size(prompt+suffix)
        if budget<0:
            return "Could you shorten that question so it fits the local model?"
        for turn in reversed(turns[-8:]):
            pair = message("user",turn["question"])+message("assistant",turn["reply"])
            if size(pair+history)>budget:
                break
            history = pair+history
        response = llm(prompt+history+suffix,temperature=0.2,repeat_penalty=1.12,
                       max_tokens=150,stop=["<|im_end|>","<|im_start|>","\nUser:"])
    return response["choices"][0]["text"].strip() or "Could you rephrase that?"


def answer(text, turns, day):
    text = text.strip()
    s = text.lower().replace("’","'").replace("off-peak","off peak")
    if not s or "<|" in s or len(text)>600:
        return {"reply":"Please send a short, plain-text question."}
    previous = next((t for t in reversed(turns) if t.get("call")), {})
    last = previous.get("call","").split()
    context = previous.get("context",{})
    seed,rain,rush = day["seed"],int(day["rain"]),int(day["rush"])
    follow = bool(re.search(r"\b(again|instead|same|now|what about|how about|that|it|there|then|also|another|and if)\b",s))
    if re.search(r"\b(don't|dont|do not|never|cancel|stop simulating|avoid|not|skip|except|instead of)\b",s) or re.search(r"\b(no|without)\b(?! (rain|rush))",s):
        return {"reply":"I haven’t run anything. What would you like to check instead?"}
    if re.fullmatch(r"(hi|hey|hello|salam|help|what can you do)[!.? ]*",s):
        return {"reply":"Hi! I can plan routes, run a day, check delay risk or reschedule deliveries. What would you like to try?"}
    if previous and re.search(r"\b(what did i ask|last request|repeat that|last answer)\b",s):
        return {"reply":previous["question"]+"\n\n"+previous["reply"]}
    # Only explicit or unambiguous references can become tool arguments.
    for i,word in enumerate(("one","two","three","four","five","six","seven","eight","nine","ten"),1):
        s = re.sub(r"\b(stop|day|parcel)\s+"+word+r"\b",rf"\g<1> {i}",s)
    compound = re.fullmatch(r"(?:simulate|run) day (\d+) (?:and|then|and then) (.+)",s)
    if compound:
        seed = int(compound[1])
        if not 1<=seed<=30:
            return {"reply":"Choose a simulation day from 1 to 30."}
        s = compound[2]
    nums = re.findall(r"\d+",s)
    if len(nums)>1 or re.search(r"-\d",s):
        return {"reply":"Please give me one stop, day or parcel number at a time."}
    n = int(nums[0]) if nums else None
    number_only = bool(re.fullmatch(r"(?:what about |how about |and |try |number )?#?\d+[?.! ]*",s))
    ref = turns[-1].get("awaiting") if turns else None
    prior = ref or (last[0] if last else "")
    event_names = [r"rush parcel|urgent (?:parcel|order|delivery)",r"depot (?:outage|closure|closed|closes|is closed|shuts)|close the depot",
                   r"vehicle breakdown|(?:van|truck|vehicle) (?:breaks down|breakdown|broke down|is broken)"]
    events = [i for i,pat in enumerate(event_names) if re.search(pat,s)]
    wet = bool(re.search(r"\brain(?:ing|y|s)?\b|\bwet\b",s))
    dry = bool(re.search(r"\bdry\b|no rain|without rain|clear weather|sunny|rain (?:stops|off)|turn off rain|stop raining",s))
    off = bool(re.search(r"off peak|no rush|outside rush|without rush|light traffic|rush hour off|turn off rush",s))
    peak = bool(re.search(r"rush hour|heavy traffic|peak hour",s))
    risk = bool(re.search(r"\brisk\w*|probability|chance|likelihood|how likely|will .*late",s))
    conditions = wet or dry or off or peak
    change_weather = conditions and not risk and bool(re.search(
        r"\b(what if|what happens if|set|switch|turn|enable|disable|start|make it|change|apply|stop raining|rain stops)\b",s))
    if follow and context and last[0]=="query_risk" and not change_weather and (risk or conditions):
        rain,rush = context["rain"],context["rush"]
    if dry: rain = 0
    elif wet: rain = 1
    if off: rush = 0
    elif peak: rush = 1
    stop = re.search(r"\bstop\s*#?\s*\d+\b",s)
    date = re.search(r"\bday\s*#?\s*\d+\b",s)
    priority = bool(re.search(r"\b(first|prioriti[sz]e|priority|before (?:the )?others)\b",s))
    if (re.search(r"\b(preview|show|explain|describe|what is|how do|would|could|if i)\b",s)
            and not re.search(r"^(?:could|would) you\b",s)):
        priority = False
    if re.search(r"\b(remove|clear|undo|reset|disable)\b",s) and (events or priority):
        return {"reply":"Use Priority stop or Disruptions in the sidebar to remove that setting."}
    if re.search(r"\b(disable rain|disable rush hour)\b",s):
        if wet: rain = 0
        if peak: rush = 0
    if re.search(r"\b(how many|number of) (vans|vehicles|trucks)\b",s):
        return {"reply":f"The fleet has {cfg['fleet']} vans. Each can carry up to {cfg['capacity']} parcels per trip."}
    if risk and re.search(r"\b(east|west|north|south)\b",s):
        side = re.search(r"\b(east|west|north|south)\b",s)[1]
        grid = surface(rain,rush)
        values = [p for (r,c),p in grid.items() if
                  {"east":c>12,"west":c<12,"north":r<12,"south":r>12}[side]]
        return {"reply":f"On the {side} side, the average estimated delay risk across {len(values)} open cells is {sum(values)/len(values):.1%}. Individual roads range from {min(values):.1%} to {max(values):.1%}."}
    if re.search(r"\b(what is|what are|explain|how does|how do you)\b",s) and not (risk or nums or events):
        return {"reply":talk(text,turns,day)}
    if "parcel" in s and nums and not events:
        rows,held = day["rows"],day["pending"]
        row = next((r for r in rows if r["parcel"]==n),None)
        if row:
            return {"reply":f"Parcel #{n} was assigned to van {row['van']} in slot {row['slot']} for stop {row['stop']}. Its recorded status was {row['status'].lower()}."}
        return {"reply":f"Parcel #{n} is on hold." if n in held else "I couldn’t find that parcel in this schedule."}
    if "held" in s or "on hold" in s:
        ids = day["pending"]
        return {"reply":("Held parcels: "+", ".join(map(str,ids))+". They have no feasible delivery slot left.") if ids else "There are no held parcels in this schedule."}
    if re.search(r"on[- ]time|interceptions|how many (?:deliveries|parcels)|summari[sz]e|how did .*go",s) and not date:
        a,b,c = day["metrics"]
        return {"reply":f"Operations day {seed} has {len(day['rows'])+len(day['pending'])} parcels. {a:.1f}% were on time, travel cost was {b:,.1f} units and the blocker intercepted {c} trips."}
    apply = False
    if events or "reschedule" in s or "reassign" in s:
        if len(events)!=1 or nums and not date:
            return {"reply":"Which disruption should I use? I can handle a rush parcel, depot outage or vehicle breakdown, one at a time."}
        if date:
            seed = n
        if not 1<=seed<=30:
            return {"reply":"Choose a simulation day from 1 to 30."}
        idx = events[0]
        request = "Reschedule after a "+cfg["events"][idx].lower()
        expected = f"reschedule {idx+1}"
        apply = bool(re.search(r"\b(reschedule|reassign|apply|simulate|trigger|enable|add|close|activate|what if|what happens if)\b",s))
    elif stop or priority or (number_only and prior=="plan_route") or re.search(r"\b(route|directions|navigate|deliver to|path to)\b",s) or (follow and prior=="plan_route" and conditions and not risk and not change_weather):
        if not nums and follow and prior=="plan_route" and last:
            n = int(last[1])
        if date or not n or n>len(stops):
            return {"reply":"Which delivery stop should I route to? Enter a number from 1 to 5.","awaiting":"plan_route"}
        request = f"Find a route to stop {n}"
        expected = f"plan_route {n}"
        apply = priority and bool(stop) and not risk
    elif date or (number_only and prior=="simulate") or re.search(r"\bsimulate\b|run (?:a |the )?(?:simulation|day)|run today",s):
        if not nums and re.search(r"today|current|this day|again|selected",s):
            n = seed
        if not n or n>30:
            return {"reply":"Which day should I simulate? Enter a number from 1 to 30.","awaiting":"simulate"}
        request = f"Simulate day {n}"
        expected = f"simulate {n}"
        apply = bool(re.search(r"\b(simulate|run|switch|change|load|set|open|go to)\b",s)) or number_only
    elif risk or wet or dry or off or peak:
        if nums:
            return {"reply":"I can estimate overall delay risk for rain or dry weather, during rush hour or off peak. Which conditions should I use?"}
        request = "Delay risk in "+("rain" if rain else "dry weather")+(" during rush hour" if rush else " off peak")
        expected = f"query_risk {rain} {rush}"
        apply = change_weather
    else:
        return {"reply":talk(text,turns,day)}
    if compound and not apply:
        return {"reply":"Please send the day change and the next instruction separately. Operations has not changed."}
    proposed = propose(text if len(text)<=200 else request)
    # Reject a mismatched proposal. Only the separately grounded request can be retried.
    call = proposed if proposed==expected else expected
    validate(request,call)
    operations = None
    if apply:
        operations = settings(day)
        operations.update(seed=seed,rain=rain,rush=rush)
        if expected.startswith("simulate "):
            operations["seed"] = n
        if operations["seed"]!=day["seed"]:
            operations["priority"] = 0
    data = execute(request,call,seed,rain,rush,operations=operations)
    result = dict(call=call,proposal=proposed,request=request)
    weather = ("rain" if rain else "dry weather")+(" during rush hour" if rush else " off peak")
    if "path" in data:
        path = data["path"]
        cost = sum(road(p) for p in path[1:])
        result.update(path=path,reply=f"From the depot to stop {n}, I found a route of {len(path)-1} moves costing {cost:.1f} travel units. I planned it for {weather}, before wind or rival encounters.")
    elif "delay" in data:
        prob = data["delay"]
        reply = f"The estimated chance of a delay is {prob:.1%} in {weather}."
        if "delay" in previous:
            delta = 100*(prob-previous["delay"])
            reply += f" That’s {abs(delta):.1f} percentage points {'higher' if delta>0 else 'lower'} than before." if delta else " That’s unchanged."
        result.update(delay=prob,reply=reply)
    else:
        seed,rain,rush = data["seed"],data["rain"],data["rush"]
        rows = [{k:v for k,v in r.items() if k!="trace"} for r in data["rows"]]
        a,b,c = data["metrics"]
        count = sum(r["status"]=="On time" for r in rows)
        total = len(rows)+len(data["pending"])
        reply = f"On day {seed}, {count} of {total} parcels arrived on time ({a:.1f}%). Travel cost was {b:,.1f} units, with {c} interceptions."
        if apply:
            result["operations"] = settings(data)
            note = f"Operations updated · Day {seed} · {data['mode']}."
            if data["mode"]!=day["mode"]:
                note += " Switched to C2 to enable scheduling."
            if day["priority"] and day["seed"]!=seed and not data["priority"]:
                note += " Cleared the previous day’s stop priority."
            if data["priority"]:
                first = next((r for r in rows if r["stop"]==data["priority"]),None)
                if first:
                    note += f" Stop {data['priority']} has first dispatch in its eligible slots, starting in slot {first['slot']} on van {first['van']}. First parcel status: {first['status']}."
                    result["focus"] = first["slot"]
                else:
                    note += " No dispatch is possible for this priority stop."
            if conditions:
                note += f" Conditions are {weather}. Delay risk is {exact(Rain=int(rain),Rush=int(rush)):.1%}."
                result["delay"] = exact(Rain=int(rain),Rush=int(rush))
            reply = note+"\n\n"+reply
        else:
            reply = "Preview only. "+reply
        if data["log"]:
            reply += "\n\n" + "\n".join(data["log"])
        if data["pending"]:
            reply += "\n\nParcels "+", ".join(map(str,data["pending"]))+" had no available delivery slot and are on hold."
        result.update(rows=rows,pending=data["pending"],metrics=data["metrics"],reply=reply)
    result["context"] = dict(seed=seed,rain=rain,rush=rush)
    return result

