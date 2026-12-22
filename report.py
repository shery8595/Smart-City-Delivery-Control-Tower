"""Two-column technical report rendered from the experiment record."""
import json
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit
from core import identity,city,cfg,meta,stops,home
from risk import parents


def build(d):
    c = Canvas("report.pdf",pagesize=(612,792))
    c.setTitle("Smart City Delivery Control Tower")
    c.setAuthor(identity)
    def label(x,y,s,size=10,font="Times-Roman",center=False):
        if s==identity:
            size = min(size, (246 if x==445 else 524)/c.stringWidth(s,font,1))
        c.setFont(font,size)
        (c.drawCentredString if center else c.drawString)(x,y,str(s))
    def page(n,title):
        if n>1:
            c.showPage()
        label(42,763,"CS-370    /    ARTIFICIAL INTELLIGENCE                                    "+cfg["source"],8)
        label(563,763,n,9)
        c.line(42,755,570,755)
        label(306,722,title,20 if n==1 else 16,"Times-Roman",True)
        label(306,702,identity,9,"Times-Italic",True)
        label(306,30,identity,8,"Times-Italic",True)
    def col(x,y,content):
        for line in content.strip().splitlines():
            if line.startswith("#"):
                y -= 6
                label(x,y,line[1:],10,"Times-Bold")
                y -= 17
            else:
                for piece in simpleSplit(line,"Times-Roman",10,251):
                    label(x,y,piece,10)
                    y -= 12
                y -= 6
        if y<35:
            raise ValueError(("Column overflow",y,content[:40]))
        return y
    def table(y,title,headers,rows,widths):
        label(306,y,title,10,"Times-Bold",True)
        label(306,y-13,identity,8,"Times-Italic",True)
        y -= 22
        for i,row in enumerate([headers]+rows):
            if i in (0,1):
                c.line(42,y,570,y)
            x = 46
            for value,w in zip(row,widths):
                font = "Times-Bold" if not i else "Times-Roman"
                if c.stringWidth(str(value),font,9)>w-5:
                    raise ValueError(("Cell too wide",value,w))
                label(x,y-13,value,9,font)
                x += w
            y -= 19
        c.line(42,y,570,y)
        return y-21
    def mapplot(cx,y,width,paths):
        u = width/city.size
        for r,line in enumerate(city.grid):
            for k,val in enumerate(line):
                c.setFillColor(["#eeeeee","#d6e4d3","#ddccba","#bedce7","#37464e"][val])
                c.rect(cx-width/2+k*u,y+width-(r+1)*u,u-.3,u-.3,fill=1,stroke=0)
        def pt(p):
            return cx-width/2+(p[1]+.5)*u,y+width-(p[0]+.5)*u
        for track,color in paths:
            c.setStrokeColor(color)
            c.setLineWidth(2)
            for a,b in zip(track,track[1:]):
                c.line(*pt(a),*pt(b))
        c.setLineWidth(.6)
        c.setStrokeColor("black")
        for i,p in enumerate([home]+stops):
            c.setFillColor("black")
            x,z = pt(p)
            c.circle(x,z,5,fill=1)
            c.setFillColor("white")
            label(x,z-2.5,i or "D",7,"Helvetica-Bold",True)
        c.setFillColor("black")
    r = d["rival"]
    s = d["summary"]
    page(1,"Smart City Delivery Control Tower")
    col(42,672,f"""#Abstract
This study tests how much a fleet gains by adding scheduling and probabilistic routing to an existing city planner. Across ten simulated days, the baseline completed {s['C0'][0][0]:.1f}% of deliveries on time under the eligibility rules. Scheduling raised the mean to {s['C1'][0][0]:.1f}%. With route risk included, it reached {s['C2'][0][0]:.1f}%. The last change also increased mean travel cost. These estimates describe a synthetic city and the generated fleet scenario.
Index Terms - heuristic search, adversarial planning, constraint satisfaction, Bayesian inference.
#I. PROBLEM AND SCOPE
The company dispatches vehicles from a single depot. Each order specifies a location, a time window, a cargo class and a load. A driver can encounter a blocker, drift sideways or lose time on a busy road. In Fleetline, the operator can replay routes, filter deliveries and ask the AI dispatcher for a route, a simulation, a revised schedule or a probability.
The four recorded CMS identifiers regenerate city {meta['instance_id']} with the same grid and stops as the OEL [1]. The project extension assigns four vehicles, 31 daily parcels, 128 stress parcels and three disruptions. We use all four identifiers to preserve this group's OEL map.
#A. Performance and environment
We divide eligible, on-time deliveries by all orders, including held parcels. Travel cost and interceptions expose trade-offs hidden by the completion rate. The grid has {city.size} rows and columns, heterogeneous terrain, fixed obstacles and five destination cells. Vehicles move in four directions.
#B. Actuators and sensors
A dispatcher assigns a vehicle and departure slot. A driver steps, returns to charge or requests a new path. Observations include coordinates, terrain, remaining battery, parcel state, weather, traffic cues and the visible opponent.""")
    c.drawImage("city-full.png",319,478,width=251,height=251*880/1160)
    label(445,464,"Fig. 1. Fleetline's 3D replay of the OEL city on day 1.",9,"Times-Italic",True)
    label(445,452,"Van 1 (blue) and van 3 (orange) leave depot D in slot 1.",9,"Times-Italic",True)
    label(445,439,identity,6,"Times-Italic",True)
    col(319,417,"""#II. SHARED ROUTING CORE
An OEL search state is a grid position and a bit mask of delivered stops. A legal edge enters an adjacent non-obstacle cell. The arrival cell costs 3, 4, 6 or 8 units for road, grass, mud or ford. The existing planner adds ten percent per outstanding parcel. For a single service leg this gives 1.1 times the terrain charge.
The heuristic adds the Manhattan distance to the nearest remaining stop to the weight of a Manhattan minimum spanning tree over those stops. Multiplication by the cheapest terrain price gives a lower bound. Any complete walk must first reach one stop and then connect the others. Obstacles, load and positive risk penalties can only raise that bound.
A* ranks states by accumulated cost plus this estimate. The plan interface returns the path including the start. The cost interface sums the weighted edges for a single leg and caches repeated calls. Unit tests compare the five outbound costs with OEL uniform-cost search.
We plan one leg at a time and use 1.1 on every leg as a fixed handling allowance. This simplifying choice overstates the cost of an empty van.""")
    page(2,"III. Adversarial Search and Wind Drift")
    y = table(673,"TABLE I. VISITED NODES FOR ONE FIXED OPENING",["Depth (plies)","Minimax","Alpha-Beta","Nodes saved"],[row+[row[1]-row[2]] for row in r["nodes"]],[132]*4)
    y = table(y-4,"TABLE II. WEIGHT SELECTION ON TWELVE DEVELOPMENT GAMES",["Progress, safety, guard, energy","Points / 24","Moves"],r["tuning"],[270,130,128])
    y = table(y-4,"TABLE III. HELD-OUT RESULTS AND WILSON INTERVALS",["Outcome","Count / 30","95% lower","95% upper"],[[k,v[0],f"{v[1]:.2%}",f"{v[2]:.2%}"] for k,v in r["counts"].items()],[132]*4)
    col(42,y,f"""#A. Alternating game
The driver maximizes utility and the blocker minimizes it. Each ply moves one piece to a legal neighbour. Capture or an empty battery ends the game with a large negative score. Arrival gives a positive score. Remaining depth rewards earlier wins and discourages earlier losses.
For a nonterminal leaf the score is -a times distance to goal, plus b times separation capped at five, plus c times the blocker's distance advantage for the third route cell, plus d times fuel. The advantage is opponent distance minus driver distance. This makes a blocker defend a future crossing.
The selected tuple was {r['best']}. Development games used seeds 0 through 11. Wins earn two points and draws one. Fewer turns break a tie.""")
    col(319,y,f"""#B. Evaluation protocol
A test game uses the first eight moves toward a rotating OEL stop and a seeded nearby blocker. Seeds 100 through 129 are held out. A draw occurs after 22 turns. The OEL wind model selects a perpendicular move with probability {meta['slip_probability']}. A blocked slip consumes energy and leaves the driver in place.
There were {r['replans']} slip replans across {r['turns']} driver turns. The driver falls back to its route outside a five-cell encounter radius. Close encounters use depth {meta['adversary_search_depth']}. Alpha-Beta prunes branches when the upper and lower bounds meet. Both procedures returned identical scores and actions at every measured depth. Table I counts recursive calls, including leaves, on a single opening. It cannot predict the savings on every street.""")
    page(3,"IV. Fleet Assignment as a Constraint Problem")
    rules = [["Window","Dispatch in the two-slot window. The planned trip must finish inside its slot."],
             ["Capability","A vehicle may carry standard cargo or a class on its compatibility list."],
             ["Payload","Each trip carries at most seven parcels, with at most two trips per van and slot."],
             ["Travel","All OEL legs, including depot returns, must fit the van's slot budget."],
             ["Depot","At most two distinct vehicles can use the depot in one slot."],
             ["Fuel twist","Outbound plus return cost must fit a full charge. Recharge at the depot."]]
    y = table(673,"TABLE IV. HARD CONSTRAINTS",["Rule","Feasibility test"],rules,[98,430])
    y = table(y,"TABLE V. SOLVER MEASUREMENTS ON SEED 1",["Orders","Method","Values tried","Time (ms)","Solved"],d["fleet"],[90,145,105,110,78])
    col(42,y,f"""#A. Decisions and data
Each variable Xj is a pair (v,t). There are four vans and eight slots. Vans 1 and 3 accept fragile goods, van 2 accepts hazmat and van 4 takes both. All accept standard cargo. Each slot admits two vans. We allow two trips per van with seven unit parcels per trip and a recharge between trips.
We draw classes and stops randomly with two-slot windows. Standard batches follow parcel ID and visit stops in numerical order. Priority orders lead their batches and routes. We check OEL leg costs against 500 battery units per trip and 1,100 time units per slot, including planned waiting. These budgets and trip limits are simulation assumptions.
#B. Complete search
Backtracking chooses the parcel with the fewest remaining pairs (MRV). When the user assigns priority, it first considers parcels for that stop, using MRV within each group. Forward checking filters the other domains after every assignment. An empty domain triggers backtracking.""")
    col(319,y,"""#C. Local repair
Min-conflicts samples a compatible pair of vans per slot then assigns random eligible pairs to orders. It picks a conflicted parcel and tests all its options for bay, load, time and battery penalties. Ties are random. Five attempts of 180 repairs cap the search. Failure cannot certify infeasibility.
#D. Interpreting Table V
For backtracking the counter records attempted branch assignments. For repair it includes initialization and every candidate scored. Domain filtering is timed but excluded from the branch count. This distinction explains why local search can test more values in less time. The table excludes shared route and domain construction.
The daily instance rewards deterministic ordering. Its relatively open windows allow early feasible choices. Repair avoids repeatedly rebuilding domains on the larger instance. These small single-run timings are sensitive to background activity. Tighter windows and many more seeds would give a stronger comparison.
Stochastic overruns remain possible. The simulator uses actual readiness for later departures and reports failed recovery separately.""")
    page(4,"V. A Bayesian Model of Delivery Delay")
    points = {"Rain":(125,643),"Rush":(300,643),"roadworks":(480,643),"Jam":(335,571),"sensor_outage":(125,571),"Late":(335,499)}
    for name,fields in parents.items():
        for f in fields:
            x,y = points[f]
            a,b = points[name]
            c.line(x,y-11,a,b+11)
            c.line(a,b+11,a-3,b+16)
            c.line(a,b+11,a+3,b+16)
    for key,(x,y) in points.items():
        c.setFillColor("white")
        c.roundRect(x-39,y-11,78,22,8,fill=1)
        c.setFillColor("black")
        label(x,y-3,key,10,"Times-Bold",True)
    label(306,465,"Fig. 2. Edges run from observed or latent causes to their effects.",9,"Times-Italic",True)
    label(306,453,identity,8,"Times-Italic",True)
    y = table(431,"TABLE VI. CONDITIONAL PROBABILITY OF STATE ONE",["Node","Ordered parents","P(1) in binary parent order"],[[name,", ".join(parents[name]) or "None","   ".join(f"{p:.4f}" for p in row)] for name,row in d["tables"].items()],[65,125,338])
    col(42,y,"""#A. Data-generating assumptions
Rain, rush hour and roadworks are independent roots with probabilities .32, .42 and .26. Rain increases sensor outage from .08 to .65. Congestion has probability .05 plus .20 for rain, .41 for rush and .26 for works. Delay has probability .025 plus .35 for congestion, .28 for works and .29 for sensor outage.
Congestion slows movement even on a dry road. A failed sensor can delay navigation with no congestion. The additive construction keeps every probability between zero and one and makes confounding paths inspectable.
The joint distribution is the product of each binary node's conditional probability given its parents. Variables are sampled in topological order using independent uniform draws.""")
    col(319,y,"""#B. Learning by counting
We simulate 20,000 observations with seed 370. For each parent configuration, divide the number of positive child states by the number of matching observations. Both methods use these fitted tables. All configurations were observed.
In Table VI a row with three parents starts at 000, then 001, 010, 011, 100, 101, 110 and 111. The leftmost parent changes slowest. State zero has probability one minus the reported value. For example the last entry for Late applies when congestion, works and sensor outage all occur.
The model is internally testable but has no field calibration. The daily simulator uses a spatial works indicator and rain-sensitive sensors as evidence. Its local risk mix can differ from the distribution used for training.""")
    page(5,"VI. Inference and Risk-Aware Routing")
    y = table(673,"TABLE VII. EXACT INFERENCE AND REJECTION ESTIMATES",["Query","Exact","1,000","Kept","100,000","Kept"],[[f"Q{i+1}",f"{a:.5f}",f"{b:.5f}",n,f"{z:.5f}",k] for i,(_,__,a,b,n,z,k) in enumerate(d["queries"])],[88]*6)
    route = d["route"]
    if route:
        for x,key,color in [(170,"base","#b34921"),(442,"aware","#007562")]:
            mapplot(x,355,174,[(route[key],color)])
        label(306,336,f"Fig. 3. Base (left) and risk-aware (right) paths from {route['origin']} to {route['goal']}.",9,"Times-Italic",True)
        label(306,324,identity,8,"Times-Italic",True)
        y = table(303,"TABLE VIII. ALTERNATIVES UNDER RAIN AND RUSH HOUR",["Path","Physical cost","Risk-weighted objective"],[[k]+v for k,v in zip(["Base","Risk-aware"],route["scores"])],[140,150,238])
    col(42,y,"""#A. Evidence and explaining away
Q1 and Q2 ask about delay in rainy rush hour and dry off-peak conditions. Q3 asks about works given congestion. Q4 adds rush hour. The lower posterior in Q4 illustrates explaining away. Rush hour offers a competing explanation for an observed jam.
pgmpy variable elimination [2] sums out hidden states. Our sampler rejects draws that disagree with the evidence. Increasing the sample size reduced error for Q1 and Q2. Q3 and Q4 were slightly less accurate, though both remained within 0.5 percentage points of exact inference.""")
    col(319,y,f"""#B. Road pricing
A* prices entry as c times (1 + {cfg['lambda']} P(delay)). Works occupy columns 12 to 14 except every sixth row. Rain disables ford sensors and cells with (r+2c) mod 7 = 0. Local evidence allows paths with similar terrain to have different risk. A uniform multiplier would preserve path order.
Figure 3 illustrates that the planner accepts extra travel when expected exposure falls. A risk-weighted objective is a preference score. It does not equal elapsed time, which depends on realized delays and wind.""")
    page(6,"VII. Daily Simulation and Configuration Comparison")
    y = table(673,"TABLE IX. PER-DAY RESULTS, ORDERED C0 / C1 / C2",["Day","On time (%)","Cost","Interceptions"],[[i+1]+[" / ".join(f"{d['days'][m][i][k]:.1f}" for m in s) for k in range(3)] for i in range(10)],[55,150,190,133])
    y = table(y,"TABLE X. MEAN AND TWO-SIDED 95% CONFIDENCE INTERVAL",["Mode","On time (%)","Cost","Interceptions"],[[m]+[f"{a:.2f} [{b:.2f}, {z:.2f}]" for a,b,z in vals] for m,vals in s.items()],[53,145,185,145])
    col(42,y,"""#A. Paired scenario design
Days 1 through 10 reuse the same order generator, weather, wind and rival rules across modes. C0 runs the original planner with a round-robin manifest. C1 adds the constraint schedule. C2 also prices delay exposure. Disruptions are tested separately to isolate the three configurations.
An order counts on time only if its vehicle is eligible, the departure is within the window and arrival precedes the closing boundary. Ineligible baseline trips are simulated for comparison and count as service failures. They must never be authorized in a real fleet.
The movement bill includes realized terrain charges on all legs and failed attempts. Each delay draw adds eight time units. Returned vehicles recharge. A failed trip requires 100 units of recovery. Captures count only actual contact with the blocker.""")
    col(319,y,"""#B. Statistical interpretation
Each interval uses the sample mean plus or minus 2.262 times the sample standard deviation divided by the square root of ten. The day is the unit of replication. Ten dates give limited precision, especially for rare captures.
C0 alternates between the first two vans. C1 considers all four and favours earlier slots, then lighter assignments. This changes batches and rival exposure as well as cargo eligibility. The baseline is deliberately weak, so the gain is specific to this comparison.
C2 matches C1 on mean service and interceptions. Its mean bill is higher. Risk pricing changes some paths, but these ten days do not show a service gain. More varied weather, calibrated delay costs and narrower timing margins would better test the trade-off.
The game trials in Table III cover short encounters. Here a blocker faces the first leg when the slot, zero-based van index and day sum to a multiple of three. A capture can affect multiple parcels.""")
    page(7,"VIII. Natural-Language Dispatch and Recovery")
    y = table(673,"TABLE XI. RAW QWEN PROPOSALS BEFORE CHAT CORRECTION",["Request","Expected","Generated","Finding","Raw gate"],d["audit"],[207,93,89,76,63])
    y = table(y,"TABLE XII. INDEPENDENT DAY 1 DISRUPTION RUNS",["Event trace"],[[line] for lines in d["events"] for line in lines],[528])
    good = sum(row[3]=="correct" for row in d["audit"])
    col(42,y,f"""#A. Tool interface
A local Qwen2.5 0.5B Instruct model [3] decodes a tool name and integers under a grammar. Greedy decoding and a fixed prompt keep repeated calls comparable. The prompts and expected calls are defined independently of the generated proposals.
The dispatcher produced {good} correct calls out of ten. A well-formed proposal can still be wrong. A stop number invented in response to a weather question has no support in the prompt. An incorrect rush-hour flag also changes the posterior. Table XI records the proposed values before validation.
The raw validator checks numbers, event labels and weather flags. A blocked row means the proposed call failed this test. Page 8 shows what happened when the same request reached the full chat dispatcher. All actions run on simulated data.""")
    col(319,y,"""#B. Recovery policy
Completed jobs stay fixed. Slot 3 adds five urgent standard parcels. A depot outage blocks slots 5 and 6. At slot 6, vehicle index 2 (van 3) breaks down for the rest of the day. Each event triggers a solve from actual vehicle readiness. Prior restrictions remain active.
Orders without a valid domain stay on hold and count against service. In the day 1 outage, four orders have no remaining window. The scheduler reassigns the rest with MRV and forward checking.
Table XII shows how many pending assignments changed in each independent run. The dashboard can also combine events. The 3D replay in Fig. 4 moves through recorded steps in the selected departure slot. Different terrain durations mean the replay index does not represent a shared wall clock.""")
    page(8,"IX. Conversational Dispatch in Fleetline")
    chat = d["chat"]
    cases, dialogue = chat["independent"],chat["dialogue"]
    hits = sum(x["matched"] for x in cases)
    fixes = [x for x in cases if x["corrected"]]
    y = table(673,"TABLE XIII. CHAT CORRECTIONS ON THE TEN REQUESTS IN TABLE XI",
              ["Request","Qwen suggested","Chat executed","Result"],
              [[x["question"],x["proposed"],x["executed"],"Match" if x["matched"] else "Mismatch"]
               for x in fixes],[207,120,119,82])
    y = table(y,"TABLE XIV. A SEPARATE SEVEN-TURN CONVERSATION IN MESSAGE ORDER",
              ["User message","Proposed","Executed","Action"],
              [[x["question"],x["proposed"] or "None",x["executed"] or "None",
                "Clarify" if not x["executed"] else "Correct" if x["corrected"] else "Accept"]
               for x in dialogue],[207,116,116,89])
    col(42,y,f"""#A. From a message to an answer
The operator types a message and presses Enter. For an operational request, Qwen proposes a tool and its arguments. Python rules separately extract a stop, day, event or weather flags. The rules can reuse a previous day or change one weather condition while keeping the other fixed.
If the two calls disagree, the dispatcher discards the model proposal. It validates the rule-derived call against a normalized request before execution. Tool details shows the rejected suggestion and the executed call. An out-of-range stop triggers clarification without running a route.
The simulator supplies route length, cost, schedules and risk. The interface also offers route replay and expandable schedules. Open-ended explanations use Qwen with recent messages and can be inaccurate.
#B. What the test measured
For each of the ten prompts we started with empty history, day 1, rain and rush hour. The final call matched the test key in {hits} of {len(cases)} cases, with {len(fixes)} replacements. The reference answers are used only for scoring. This test measures the selected tool and arguments. It does not establish general language accuracy.""")
    trial = chat["priority_test"]
    col(319,y,f"""#C. Operations and follow-ups
In Table XIV the first two requests preview paths. Simulating day {chat['recovery_day']} changes Operations. The depot outage then updates that day's schedule. The risk question reads a probability. The dry-weather follow-up reruns the fleet with rush hour still active. Delay risk falls from 54.3% to 31.1%. Qwen suggested stop 4 for this follow-up. Validation corrected it. Stop 99 left the dashboard unchanged.
#D. Priority dispatch
In a separate rainy day 1 test, asking for stop 5 first changed the slot 1 parcel destinations from {trial['before']} to {trial['after']}. These lists follow dispatch order. In each eligible slot the selected stop leads its trips. Other vans wait for the first attempt. A later window, an outage or interception can prevent an early delivery.
Changing day clears stop priority and retains weather, wind and disruptions. The sidebar can clear priority or change conditions manually. A browser key links saved settings and threads to local SQLite records. Opening an old chat displays past results without replaying its commands. All effects stay inside the simulator.""")
    page(9,"X. Fleet Replay and Minimax Demonstration")
    def shot(x,y,w,h,image):
        c.drawImage(image,x,y,width=w,height=h,preserveAspectRatio=True,anchor="c")
    shot(42,487,251,202,"dashboard.png")
    shot(319,487,251,202,"city-risk.png")
    label(306,474,"Fig. 4. Day 1, slot 1. Operations (left) and the delay overlay at move 22 (right). Compare the terrain in Fig. 1.",9,"Times-Italic",True)
    col(42,459,"""#A. Reading the city
Buildings mark blocked cells. Blue follows van 1 and orange follows van 3. D marks the depot. The camera can rotate or switch to 2D. A replay counts moves. The manifest gives arrival times.""")
    col(319,459,"""#B. Estimated delay risk
Green marks up to 30% risk, amber above 30% through 50%, and red above 50%. Switching the overlay on reveals the estimates for each cell while preserving the route.""")
    shot(42,178,251,202,"minimax.png")
    shot(319,178,251,202,"interception.png")
    label(306,165,"Fig. 5. Stop 4 demo, seed 9. Minimax explores 173 nodes at move 6 (left). Capture at move 12 pauses replay (right).",9,"Times-Italic",True)
    col(42,148,"""#C. Red Blocker and capture alert
Normally a Blocker appears on a trip's first leg when the day, slot and zero-based van index sum to a multiple of three. Force Rival Encounter adds one to every first leg for this session. When both vehicles occupy one cell, the replay pauses and marks the coordinates. Jump to interception skips to a recorded capture.""")
    col(319,148,"""#D. Two repeatable outcomes
Minimax vs Blocker runs two independent trips from the depot to stop 4 with 16% wind slip. The van uses A* beyond five cells and Minimax within that range. Seed 9 ends at (3, 10) after 12 moves. Seed 4 reaches the stop in 21 moves. These examples are separate from the held-out games and the ten-day experiment.""")
    page(10,"XI. Ethics, Limitations and Reproduction")
    col(42,673,"""#A. Unequal service and uncertainty
A road can be expensive to serve for reasons residents cannot control. A flooded crossing, recurring construction or sparse road network can make a neighbourhood appear costly on most days. If dispatchers optimize only average cost, a repeatedly delayed district can disappear inside an improving citywide mean. Customers waiting for medicines or temperature-sensitive food have less flexibility than the aggregate metric implies.
The current planner preserves assigned destinations and changes their approach paths. Its dashboard exposes cell-level risks, delivery windows and trip outcomes. A held order remains visible as a failure. These measures let an operator trace a decision but cannot guarantee equal service.
Before deployment, compare missed windows, extra distance and waiting times by district and parcel class. Report the number of observations alongside each rate. A small district with few trips should receive manual review before a noisy rate changes policy. Reserve capacity for repeatedly missed customers and set an escalation threshold for urgent deliveries. Record overrides and revisit them with the people affected.
#B. Automation and consent
The dispatcher can produce a confident command containing a destination the operator never mentioned. The audit demonstrates this failure directly. Constrained syntax, argument checks and a simulated environment reduce immediate harm. Exact phrase checks still reject valid paraphrases and cannot reliably detect negation or conflicting instructions.
Fleetline stores chats and active settings locally in plain text. Shared profiles can expose them. Delete demo threads, reset settings separately and exclude the database from submissions. Clearing browser storage alone leaves records on disk.
A real deployment should preview the affected orders, require approval for changes and let drivers reject infeasible plans. Free-text answers should be checked against the underlying tool results.
Risk estimates here describe a simulated distribution. Communicating them as measured neighbourhood statistics could stigmatize communities and encourage unjustified service exclusions.""")
    col(319,673,"""#XII. LIMITATIONS AND CONCLUSION
The model assumes unit parcel loads, immediate depot recharge, fixed nominal travel budgets and a single blocker per selected trip. Traffic is sampled independently on each traversed cell given local evidence. Real drivers share incidents and queues. A common incident can delay many vehicles together.
The simulation records arrival times separately from physical cost. Recovery towing consumes time without adding a monetary penalty. This can make early failures look cheap. A deployment study should include recovery costs and compare service at equal safety standards.
Scheduling improved service on the generated workload. Risk pricing needs further study. The generated parameters are fixed but traffic probabilities, battery budgets and timing assumptions are synthetic.
#A. Reproduction
Run verify_city.py to compare the four-ID grid against the saved instance. Run run_all.py from the repository root to repeat tuning, held-out games, scheduling, inference, day comparisons and the local dispatcher audit. The experiment record is results.json. Timings vary by host. The README gives the tested Python setup, model checksum and dashboard commands.
In Operations, replay day 1, enable Risk overlay and filter the schedule by status. Select Depot outage and inspect the held parcels. In AI dispatcher, request stop 3 first. Experiments shows the ten saved days, independent of the current sidebar settings.
#REFERENCES
[1] CS-370 Artificial Intelligence, Smart City Delivery Control Tower, semester brief and group OEL implementation, course materials.
[2] A. Ankan and A. Panda, pgmpy: Probabilistic Graphical Models using Python, Proc. Python in Science Conference, 2015. Software version 0.1.19.
[3] Qwen Team, Qwen2.5-0.5B-Instruct-GGUF, Q4_K_M model weights. Local inference via llama-cpp-python 0.3.18.
[4] S. Russell and P. Norvig, Artificial Intelligence: A Modern Approach, 4th ed. Pearson, 2020.""")
    c.save()


if __name__=="__main__":
    build(json.loads(Path("results.json").read_text(encoding="utf8")))



