import re
from functools import lru_cache
from threading import Lock
from core import home,stops,plan,cfg
from risk import exact,surface
from day import simulate

CASES = [
 ("Deliver stop 3 first","plan_route 3"),
 ("Find a route to stop 1","plan_route 1"),
 ("Navigate to stop 5","plan_route 5"),
 ("Simulate day 2","simulate 2"),
 ("Run the simulation for day 7","simulate 7"),
 ("Reschedule after a rush parcel","reschedule 1"),
 ("Reassign deliveries after a depot outage","reschedule 2"),
 ("Reschedule for a vehicle breakdown","reschedule 3"),
 ("What is the delay risk in rain during rush hour?","query_risk 1 1"),
 ("Estimate delay in dry weather off peak","query_risk 0 0")]
LOCK = Lock()


@lru_cache(None)
def model():
    from llama_cpp import Llama
    return Llama(model_path="models/qwen.gguf",n_ctx=1024,n_threads=4,verbose=False,seed=370)


def propose(text):
    from llama_cpp import LlamaGrammar
    if not text.strip() or len(text)>200 or "<|" in text:
        raise ValueError("Enter a short delivery request")
    prompt = """<|im_start|>system
Translate one user command to a tool and its integer parameters. Copy the requested number.
plan_route STOP for delivery or directions
simulate DAY for running a day
reschedule EVENT for changes: rush parcel=1, depot outage=2, vehicle breakdown=3
query_risk RAIN RUSH for delay probability. Rain=1 dry=0. Rush hour=1 off peak=0.
Examples:
Send driver to stop 4 -> plan_route 4
Play day 6 -> simulate 6
Change schedule due to depot outage -> reschedule 2
Delay risk in rain off peak -> query_risk 1 0
<|im_end|>
<|im_start|>user
"""+text+"<|im_end|>\n<|im_start|>assistant\n"
    grammar = LlamaGrammar.from_string('root ::= (("plan_route " | "simulate " | "reschedule ") [0-9] [0-9]? | "query_risk " [01] " " [01])',verbose=False)
    with LOCK:
        return model()(prompt,grammar=grammar,temperature=0,max_tokens=16)["choices"][0]["text"].strip()


def validate(text,call):
    if not call.strip() or re.search(r"\b(no|not|never|cancel|don't|without)\b",text.lower()):
        raise ValueError("Please give a single positive delivery instruction.")
    tool,*args = call.split()
    s = text.lower()
    nums = re.findall(r"\d+",s)
    if tool in ("plan_route","simulate"):
        key = "stop" if tool=="plan_route" else "day"
        limit = len(stops) if key=="stop" else 30
        if (len(args)==1 and nums==args and 1<=int(args[0])<=limit
            and re.search(r"\b"+key+r"\s*#?"+args[0]+r"\b",s)):
            return tool,int(args[0])
    elif tool=="reschedule" and not nums:
        found = [str(i+1) for i,e in enumerate(cfg["events"]) if e.lower() in s]
        if len(found)==1 and found==args:
            return tool,int(args[0])
    elif tool=="query_risk" and not nums:
        if (("rain" in s)!=("dry" in s) and ("rush" in s)!=("off peak" in s)
            and args==[str(int("rain" in s)),str(int("rush" in s))]):
            return tool,tuple(map(int,args))
    raise ValueError("Unverified tool or arguments. Specify stop/day number, exact event, or rain/dry and rush/off peak.")


def execute(text,call,seed=1,rain=0,rush=0,*,operations=None):
    tool,arg = validate(text,call)
    if operations is not None:
        if tool=="simulate":
            operations["seed"] = arg
        elif tool=="reschedule":
            operations["events"] = sorted(set(operations["events"]) | {arg-1})
        elif tool=="plan_route":
            operations["priority"] = arg
        elif tool=="query_risk":
            operations["rain"],operations["rush"] = arg
        if operations["mode"]=="C0" and (operations["priority"] or operations["events"]):
            operations["mode"] = "C2"
        return simulate(**operations)
    if tool=="query_risk":
        return {"delay":exact(Rain=arg[0],Rush=arg[1])}
    if tool=="plan_route":
        return {"stop":arg,"path":plan(home,[stops[arg-1]],surface(rain,rush))}
    if tool=="simulate":
        return simulate(arg)
    return simulate(seed,events=[arg-1],rain=rain,rush=rush)


def audit():
    rows = []
    for text,expected in CASES:
        call = propose(text)
        issue = "wrong tool" if call.split()[0]!=expected.split()[0] else "wrong value" if call!=expected else "correct"
        try:
            execute(text,call)
            status = "executed"
        except ValueError:
            status = "blocked"
        rows.append([text,expected,call,issue,status])
    return rows
