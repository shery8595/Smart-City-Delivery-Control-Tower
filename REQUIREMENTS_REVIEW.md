# CS-370 project requirements review

Shehryar (486677) | Jamshaid (457145) | Danish (466331) | Ibrar (487085)

**Scope.** This review compares Fleetline with the four-page Smart City Delivery Control Tower brief. It covers the generated city 27cf41b2, the current local application and the [ten-page report](report.pdf). The four technical tasks have implementations and measured results. The team still needs to resolve the identification, academic integrity and submission items below.

## Items to resolve before submission

1. **Full names.** The brief requires every member's full name and CMS ID on every output. The project has one name per member, as supplied. Confirm these are the names required for marking. If additional names are needed, update `config/team_config.py`, regenerate the results and report, update the guides and summary footer, and replace any screenshots. Keep the identification line visible when capturing maps, tables, plots or the chat. Browser crops and third-party logs can omit it.
2. **Original work.** The brief specifically requires the group's own OEL heuristic, rival evaluation and Bayesian tables. The implementation received AI assistance. Technical tests cannot establish authorship, permission to submit AI-assisted work, or individual understanding. Each member should be able to derive, explain and modify the submitted models. Check the course rules and seek instructor guidance on the assisted work before claiming originality.
3. **Repository handoff.** The project includes the source, configuration, grid, project settings, results, report and guides. Private chat data, logs and the virtual environment stay local. The model is ignored by Git. The README documents its download and checksum. A machine without internet needs the model and dependencies prepared in advance.
4. **Format and live assessment.** The report uses a custom two-column IEEE-style layout. It has ten pages. No official template was provided for a separate conformity check. The team must still perform the demonstration, technical walkthrough and viva. Individual marks depend on those live steps.

## Evidence for each requirement

### Shared OEL and instance — brief page 1

- **Verified.** `verify_city.py` reproduced the OEL grid and project extension. The brief allows three or four students but describes three IDs in its command example. Using all four supplied IDs reproduces the saved OEL city. The [generated instance](project.json) contains the fleet, capabilities, two extra causes and three event targets.
- **Verified.** `core.py` exposes `plan(start, goals)` and `cost(a, b)`. The planner reuses the OEL city, search and heuristic modules. The city test compares the five depot-to-stop costs with uniform-cost search. Report page 1 describes the performance measure, environment, actuators, sensors and heuristic.
- **Verified for a live parameter example.** Changing day 1 wind slip from 0.16 to 0.30 in rainy rush hour changed C2 travel cost from 3,217.5 to 3,844.5. The parameter change affects the selected simulation. The saved experiment comparison remains fixed until regenerated.

### Task 1 — rival agent, report pages 2 and 9

- **Verified in Chrome.** The dedicated Minimax vs Blocker tab shows [a planned move](minimax.png) and [the red capture alert](interception.png). Seed 9 paused at move 12 at (3, 10). Seed 4 reached stop 4 in 21 moves. The session-only Force Rival Encounter toggle added rivals to day 1 slot 1, and Jump to interception showed van 1 caught at move 8. Switching it off restored normal service. The demonstration and override leave the saved experiments unchanged.

- **Verified.** `rival.py` alternates driver and blocker moves on short OEL route segments. A shared recursive search runs as Minimax with pruning disabled or as Alpha-Beta with pruning enabled. The assigned depth is five. Table I records nodes for every depth. Both modes returned the same decisions. At depth five they visited 598 and 87 nodes respectively.
- **Verified.** Three weight sets were tested over twelve development games each. The four features are goal distance, capped separation, waypoint advantage and remaining fuel. Tables II–III separate tuning from 30 held-out games. There were 2 wins, 10 draws, 18 losses and 68 slip replans in 423 turns. The report gives 95% Wilson intervals. The low win rate is a limitation.

### Task 2 — scheduling, report page 3

- **Verified on the assigned workloads.** The variables pair a van with a slot. Table IV lists the delivery window, cargo eligibility, payload, inter-stop OEL travel cost, depot limit and fuel/charging twist. Table V reports attempts and runtime for backtracking with MRV and forward checking and for min-conflicts on both 31 and 128 orders. Both solvers found assignments passing domain and conflict checks.
- **Modeling choice.** The generator specifies two bays and capacity seven. The simulator permits two distinct vans per slot and up to two sequential trips per van, with immediate recharge at the depot. One trip per van would allow only 112 parcels over eight slots. The 500-unit battery, 1,100-unit slot budget and unit parcel loads are assumptions. The CSP uses nominal travel times. Actual slips and delays can lead to missed windows.

### Task 3 — delivery risk, report pages 4–5

- **Verified.** `risk.py` generates 20,000 synthetic observations and counts conditional probabilities for rain, rush hour, roadworks, sensor outage, congestion and delay. Figure 2 and Table VI show the graph and all conditional tables. State-zero probabilities are complements.
- **Verified.** Four pgmpy exact queries are compared with manually implemented rejection sampling at 1,000 and 100,000 draws. Knowing rush hour alongside congestion reduces the inferred probability of roadworks from 39.69% to 34.30%, illustrating explaining away. Larger samples reduced error for two queries and slightly increased it for two.
- **Verified.** The planner multiplies cost by 1 + 1.16 × P(delay). Figure 3 and Table VIII show different paths. Physical cost rises from 111.1 to 114.4 while the risk-weighted objective falls from 162.16 to 161.12.

### Task 4 — integration and dispatcher, report pages 6–8

- **Verified.** The integrated loop in `day.py` schedules, routes and moves vans with wind and blocker encounters. It reschedules during a five-parcel rush in slot 3, a depot outage in slots 5 and 6, and a van 3 breakdown from slot 6. The tests exercise individual events and all three together. Four orders remain held in the separate day 1 outage test because no feasible slots remain.
- **Verified.** The local Qwen model proposes `plan_route`, `simulate`, `reschedule` and `query_risk`. The brief requires an LLM agent and permits any LLM library. An external API is optional. Table XI logs the ten expected and proposed calls. The model incorrectly cleared the rush flag once and proposed a route to stop 1 instead of a dry off-peak risk query.
- **Verified.** In the full chat, the rules rejected those two proposals and validated their replacements. All ten final calls matched the expected tool and arguments. The additional seven-turn check retained day 2, corrected an invented route to stop 4 on a weather follow-up and requested clarification for stop 99. Saved chat history was also tested in Chrome by refreshing, reopening and deleting a test thread. The automated Streamlit test covers a new thread and reopening within the session.
- **Verified priority and Operations control.** “Deliver stop 5 first” changed the slot 1 destination list from 3, 4, 4, 5 to 5, 3, 4, 4 on rainy day 1 in C2. The test checks the first actual arrival as well as the schedule. A priority request for stop 2 on day 1 respected its first available window in slot 3. The solver keeps capacity, capability, battery, time and depot constraints. Other vans wait until the priority attempt in that slot. Interception and missed windows remain possible.
- **Verified synchronization.** Streamlit tests cover priority, dry weather, rain, a day change, combined disruptions and invalid input. Chrome tests confirmed that priority, day 5 and a depot outage persisted on reload. Operations settings and chat messages share a local database but have separate lifetimes. A new chat, reopening a thread or deleting a thread does not reset the fleet.
- **Limits.** A simple route or risk question remains read-only. Explicit commands rerun the day, without commanding real vehicles or editing the saved experiments. Changing day clears priority. C0 switches to C2 for commands requiring scheduling. The audit measures the tested calls and settings, not every possible phrasing.
- **Verified.** Tables IX–X report ten days for C0, C1 and C2 with means and 95% intervals for service rate, physical cost and interceptions. C0 uses OEL routing with a naive manifest, C1 adds scheduling and C2 adds risk-aware routing. C0 averaged 51.29% on time and C1 and C2 each averaged 71.29%. The baseline can assign ineligible cargo. The comparison does not establish a risk-routing benefit.

## Deliverables and checks — brief pages 3–4

- [README](README.md), [pinned requirements](requirements.txt), [results](results.json), [technical report](report.pdf) and [demo guide](DEMO.md) are present. The three-page summary is an extra study aid. The dashboard shows the map, risk, routes, rival, schedule and chat.
- Report page 1 shows the [3D replay](city-full.png). Page 9 shows the [dashboard](dashboard.png), [risk overlay](city-risk.png) and both rival screenshots. The two full-screen captures use day 1, slot 1, move 22. The renderer in city.js preserves grid coordinates and the recorded simulation. Keep the five images with report.py when rebuilding.
- Report page 10 covers unequal service, confident dispatcher errors, safeguards, local chat privacy, limitations and reproduction. The ethics discussion occupies approximately half a page.
- The project implements the core search, game, scheduling and rejection-sampling logic locally. pgmpy handles network construction and exact inference. No prohibited solver calls were identified in the reviewed project modules. A dependency listed transitively is distinct from using a library solver.
- The existing environment passed dependency checks, instance verification, seven unit tests, Streamlit chat checks and the full experiment run. A clean installation on a second machine was not tested. The [demo guide](DEMO.md) allocates 5–7 minutes to the live demonstration, 3–5 minutes to implementation and 3–5 minutes to questions.

Run the following from the project folder in PowerShell. The last command regenerates the experiment record and report without accessing saved conversations.

```powershell
.\.venv\Scripts\python -m pip check
.\.venv\Scripts\python verify_city.py
.\.venv\Scripts\python test_tower.py
.\.venv\Scripts\python check_ui.py
.\.venv\Scripts\python run_all.py
```
