# Smart City Delivery Control Tower

City 27cf41b2 uses the instructor's project generator and all four OEL IDs. The ten-page IEEE-style report is generated from measured results.

Shehryar (486677) | Jamshaid (457145) | Danish (466331) | Ibrar (487085)

## Project documents

- [Plain-language summary](Project_Summary.pdf) and [editable Word copy](Project_Summary.docx) explain the four AI tasks, live priority commands and the ten-day results.
- [Ten-page technical report](report.pdf) covers models, measurements, uncertainty, limitations and ethics. Page 9 shows the 3D map and risk overlay. Pages 7–8 compare the model with the complete chat dispatcher. The tables use [the saved experiment results](results.json).
- [Requirements review](REQUIREMENTS_REVIEW.md) maps the CS-370 brief to code, tests, report pages and outstanding submission checks.
- [Lab 15 demo and viva guide](DEMO.md) includes a normal day, a disruption, a dispatcher request and a live parameter change.
- [Pinned dependencies](requirements.txt) support the setup below. The one-command experiment run rebuilds the report and results. The summary describes the submitted run and stays fixed.

## Fleetline dashboard

![Day 1 in Operations with the 3D replay and schedule](dashboard.png)

[Full-screen 3D replay](city-full.png) and [risk overlay](city-risk.png) show move 22 of the same departure. The blue line follows van 1 and the orange line follows van 3. The map shows recorded moves. Use the manifest for arrival times.


**Operations** shows the selected day. The offline 3D map turns blocked cells into buildings. Drag to rotate and tilt, use + to zoom and drag to pan, or expand the map for a full-screen replay. Choose 2D for the original grid orientation. The camera and building heights are visual only. Keep city.js alongside dashboard_views.py. Choose a departure slot and press Play or drag the replay slider. Risk overlay colors traversable cells by delay probability without changing the routes. Hover over a cell for its coordinates and risk. Reset the camera with ↺. Filter the schedule by vehicle or status, then open Detailed manifest to inspect arrival times, delivery windows and costs.

### Task 1 · Minimax vs Blocker

Open **Minimax vs Blocker** to run a separate trip to stop 4. The blue van follows A* until the red vehicle marked R is within five Manhattan steps. Minimax then looks ahead five alternating moves. The strip below the map reports the search size and intended next cell. Wind can change the actual move.

- **Interception** uses seed 9. At move 6 the search visits 173 nodes. Press **Jump to interception** to see the red ring and the pause at move 12, cell (3, 10).
- **Successful delivery** uses seed 4 and reaches stop 4 on move 21. The two runs use 16% wind slip and ignore the sidebar. Their outcomes illustrate the algorithm and do not measure its average performance.
- **Force Rival Encounter** in the sidebar changes the active Operations simulation, including subsequent dispatcher reruns. It puts a Blocker on the first leg of each trip. Captures remain contingent on the moves. The warning identifies forced runs. Turn it off to return to the normal schedule of encounters. This override resets on browser reload. Saved experiments remain unchanged.
- With the toggle off, day 1, C2, standard order, rain, rush hour, 0.16 wind and no disruptions, slot 1 has no rival. Choose slot 2 for a normal encounter. After a capture press Play to continue if other moves remain.

[Inspect a decision](minimax.png) or [see the capture alert](interception.png).

### Dispatcher

**AI dispatcher** opens a free-text chat. Type a question and press Enter. Try “Plan a route to stop 3” followed by “What about stop 4?” Expand the reply for the map or schedule. Ask “Explain Minimax in simple words” for a general Qwen response. A route preview or delay estimate leaves Operations unchanged. An explicit dispatch command updates the sidebar, routes, schedule and metrics after a successful simulation. The reply starts with **Operations updated**. Open Operations to inspect the new plan.

- **Deliver stop 5 first** gives stop 5 priority in each slot containing its orders. The solver assigns those parcels first and puts the destination first on their trips. Other vans in that slot wait for the priority attempt. Release windows, vehicle capabilities, capacity, fuel, depot closures and the blocker still apply. Priority cannot guarantee a successful delivery or move an order ahead of its release. To clear it, select **Standard order** under **Priority stop**.
- **Simulate day 5** changes the day and clears the previous day’s priority. Weather, wind slip and enabled disruptions carry over. You can also type **Simulate day 5 and deliver stop 3 first**.
- **Reschedule after a depot outage** adds the outage to the active disruptions. Remove it from **Disruptions** to undo it. Priority and rescheduling require a scheduler. In C0 those commands switch the dashboard to C2. C1 retains its original cost model.
- **What if it starts raining?** enables rain and reruns the active day. **Turn off rain** restores dry conditions. Only C2 uses delay risk to reprice the route. **What is the delay risk in rain during rush hour?** returns an estimate without applying it.

Commands rerun a whole simulated day. They do not send real vehicles or change the saved ten-day experiment. A route preview runs from the depot using risk-aware costs. Ask one clear question at a time when combining requests would be ambiguous.

Use **New chat** to start fresh, select a title to resume it, or choose **Delete chat** to remove it. Opening a thread displays its previous replies without reapplying them. Active settings except the forced encounter override are saved separately and survive a refresh. Starting or deleting a chat does not reset them. History and settings are stored in plain text in `fleetline_chats.sqlite3` on the computer running Fleetline. A random key in browser storage links each profile to its conversations. Reopen the same address, port and browser profile. Clearing site data removes access to previous chats, but leaves the database on disk. For a shared lab computer, delete your chats and reset the sidebar before leaving. If browser storage is unavailable, history and settings last only for the Streamlit session. Keep the database out of submissions.

Qwen generates general explanations using recent messages. For a delivery command, the chat compares Qwen's proposal with a separate rule-based interpretation of the message and context. When they disagree, it rejects Qwen's proposal and validates the rule-based call. Open **Tool details** to inspect a correction. General replies and the rules can both be wrong. Check the map, schedule and parameters before relying on an answer. An invalid stop, such as 99, prompts clarification without changing the plan.

### Reading the dispatcher tests

The one-command run records three checks in `results.json`. It uses synthetic prompts and never reads private chat history.

- `audit` records the raw proposals for ten requests. Qwen matched eight. The validator blocked one wrong rush-hour value and one invented route to stop 1.
- `chat.independent` starts each request with a blank conversation. All ten final calls matched the expected tools and arguments after two corrections. This is a result for those specific prompts.
- `chat.dialogue` follows seven turns in order. The dispatcher retained day 2 for a depot outage, kept rush hour when rain changed to dry, and asked for clarification on stop 99. The model suggested a route to stop 4 on the weather follow-up. The chat corrected the call, set dry weather and reran the active day.
- `chat.priority_test` records the day 1 slot 1 destinations before and after the priority command. Stop 5 moves from the last listed parcel to the first. See the [chat](chat-preview.png) and [Operations](dashboard.png) screenshots.

**Experiments** compares ten saved days and offers a report download. A single day with Rain and Rush hour enabled can differ from the ten-day averages.

## Run on this machine

Double-click **Start Tower.cmd**. Leave the console open. Stop with Ctrl+C. The model runs locally without an API key.

Keep dashboard.png, city-full.png, city-risk.png, minimax.png and interception.png in the project folder. The report opens with the 3D city on page 1, compares routes in 2D on page 5 and shows the dashboard, risk overlay and two rival screenshots on page 9. If the interface changes, refresh the captures before rebuilding.

From PowerShell in the project folder, reproduce all experiments and the ten-page report with one command.

```powershell
.\.venv\Scripts\python run_all.py
```

Other checks and entry points

```powershell
.\.venv\Scripts\python verify_city.py
.\.venv\Scripts\python test_tower.py
.\.venv\Scripts\python check_ui.py
.\.venv\Scripts\python -m streamlit run app.py --server.address 127.0.0.1
```

The local environment uses Python 3.12. Run commands from this directory. Initial inference imports can take several seconds. The pgmpy dependency emits a setuptools deprecation warning. llama.cpp reports a smaller context than the model's maximum. Neither warning prevents execution.

## Fresh Windows installation

Use 64-bit Python 3.12. The local environment and model are excluded from Git. Keep the model in the project when copying offline. The tested dependencies are pinned in requirements.txt. The CPU wheel comes from the llama-cpp-python project.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install --only-binary=llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu -r requirements.txt
New-Item -ItemType Directory -Force models
curl.exe -fL -o models/qwen.gguf https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf
if ((Get-FileHash models/qwen.gguf).Hash -ne '74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db') { throw 'Model checksum mismatch' }
.\.venv\Scripts\python run_all.py
```

## Before submission

1. Confirm that the names in config/team_config.py match the required full names. Each output uses the names as supplied.
2. The instructor's oel_instance.py generates the settings in project.json. To reproduce the saved file in PowerShell 7, run ` .\.venv\Scripts\python oel_instance.py --project 486677 457145 466331 487085 | Set-Content -Encoding utf8 project.json` then run verify_city.py. The generator writes the matching grid. The OEL file instance.json is retained for the original loader. Use the same four IDs to preserve the city.
3. Project settings include 4 vans, 7 parcels per trip, 31 daily orders, 128 stress orders, 2 bays, 8 slots, two-slot windows, roadworks, sensor outages and risk weight 1.16. Local modeling assumptions in settings.json are a 500-unit charge, 1,100 time units per slot and at most two sequential trips per van per slot with a recharge between trips. The two-bay limit applies to distinct vans in the whole slot. With one trip per van the daily maximum would be 112, short of the stress workload.
4. Review and justify the heuristic, weights, probability assumptions and original work requirements as a group. This is an AI-assisted implementation. Every member should be able to explain and modify the submitted solution. Follow the course's academic integrity rules and disclose assistance as required.
5. Run the commands above. Inspect results.json, the generated PDF and dashboard. Restart the dashboard after editing files to clear cached settings. The Experiments tab displays the last saved run rather than current sidebar overrides.

## Code map

- world.py, heuristics.py, search.py, instance.json and grid_27cf41b2.npy come from the OEL. core.py exposes plan(start, goals) and cost(a,b) using tuple coordinates and reuses the original A* and heuristic.
- rival.py implements a shared recursive search with a switch for pruning, depth comparisons, weight tuning and held-out games. The blocker defends an upcoming route waypoint. Fuel and wind are included. Further terrain costs after the search horizon are estimated heuristically.
- fleet.py implements finite-domain pair assignments, forward checking, MRV backtracking and randomized min-conflicts. Each parcel consumes one unit. Vans batch by parcel number, visit distinct destinations in stop order and return between batches. Each trip is checked using OEL costs. Return and recharge are simplified. No shared road collision model is assumed.
- risk.py counts synthetic observations and queries pgmpy. Rejection sampling is implemented locally. Positive risk increases the price of entering a cell. The simulator adds eight elapsed units on a sampled delay. Physical cost is recorded separately.
- day.py compares a naive round-robin baseline with scheduled and risk-aware fleets. C0 is an unconstrained benchmark only. It can simulate invalid cargo matches, which count as failures. In C1 and C2 the three optional events trigger new solves for pending trips. Five urgent parcels arrive in slot 3. The depot closes in slots 5 and 6. Van 3 breaks down from slot 6. Orders left without a valid window remain held and count against service. A shared leg is billed once to its first parcel.
- dispatcher.py performs local tool inference and validation. conversation.py handles follow-ups, grounded summaries and general questions. chat_ui.py manages chat history and message display. The interface does not operate a real fleet.
- run_all.py generates results.json and calls report.py. Timings vary by machine. test_tower.py checks eight groups of invariants. check_ui.py exercises Streamlit through AppTest.
- app.py, dashboard_views.py, city.js and dashboard.css implement the Fleetline controls, map replay, schedule filters and results view. Use the slip slider for a live parameter change.

