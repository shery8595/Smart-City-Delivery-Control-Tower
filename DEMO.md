# Lab 15 walkthrough

Shehryar (486677) | Jamshaid (457145) | Danish (466331) | Ibrar (487085)

## Live demonstration, 5–7 minutes

1. Open Start Tower.cmd and select Operations. Show the roster, depot D, five numbered destinations and the OEL grid. Choose day 1, C2, rain and rush hour. Choose Standard order under Priority stop, set wind slip to 0.16 and clear Disruptions. Leave Force Rival Encounter off. These controls can remember a previous session. Read the on-time rate and physical cost.
2. Choose slot 1. Expand the map to full screen and drag to rotate the city. Buildings mark blocked cells. Zoom in, drag to pan, then reset the camera. Switch to 2D to show the same grid and return to 3D. Press Play or move the replay slider to follow V1 and V3 in slot 1. Select slot 2 to see the blocker. Filter the schedule by Intercepted and open Detailed manifest to inspect a failed delivery. The red R appears on encounters. On day 1 a van encounters the blocker when its zero-based index plus the slot and day is divisible by three. Explain a sideways wind slip and a new route from the actual position.
3. Exit full screen with Esc. Return to slot 1 and move 22. Turn on Risk overlay and return to move 22 after the dashboard refreshes. Hover over a crossing. The colors show delay estimates. The route stays the same when only the overlay changes. Compare the two paths in report Fig. 3. The planner may pay more physical cost to lower exposure.
4. Select Depot outage alone. Slots 5 and 6 close. In the day 1 test, four orders lost their entire delivery window and the scheduler reconsidered the other 11 pending orders. Clear the outage, then show Rush parcel (five extra orders in slot 3) and Vehicle breakdown (van 3 unavailable from slot 6).
5. Clear all disruptions. Note the slot 1 destinations in day 1 Operations (3, 4, 4, 5). In AI dispatcher, type “Plan a route to stop 5” for a preview. Then type “Deliver stop 5 first”. Return to Operations. The sidebar now shows Stop 5 first, and the slot 1 rows read 5, 3, 4, 4. Play the route to see the other van wait. Stop 5 now arrives at 280.0 instead of 341.4 simulation units. This is one test, not a guarantee. Try “Deliver stop 99 first” and show that priority stays at 5.
6. In Experiments open the table. C0 averaged 51.29% on time. C1 and C2 both averaged 71.29%. Scheduling improved service by 20 percentage points. The risk model changed some routes but showed no additional service gain here. For a live rerun, choose Standard order, clear all disruptions, return to day 1 with C2, rain and rush hour, then change slip from 0.16 to 0.30. In the test run the travel cost rose from 3,217.5 to 3,844.5 units. Restore 0.16.

## Task 1 demonstration

1. With the normal settings above, day 1 slot 1 has no rival. Select slot 2 to see a normal encounter. Return to slot 1 and enable **Force Rival Encounter**. The red vehicle marked R now starts on each trip’s first leg. Click **Jump to interception** to see van 1 caught at (4, 12) on move 8. Switch the toggle off before comparing fleet results.
2. Open **Minimax vs Blocker** and select **Interception**. This is an independent trip to stop 4. Scrub to move 6 and read the decision below the map. The blue van is at (3, 11). Its search checks 173 nodes and selects (4, 11). Wind can still change where it lands.
3. Press Play. At move 12 the red ring marks (3, 10) and playback pauses. Select **Successful delivery** and play to move 21. Both examples use 16% wind slip. They use different random seeds, so this comparison cannot isolate the effect of Minimax.

![Minimax planning a move](minimax.png)

![The automatic interception alert](interception.png)

**Viva answer.** A* plans the route. When the Blocker comes within five grid steps, Minimax predicts how it could respond. Alpha-Beta skips branches that cannot improve the decision. The van can still get caught because it looks only five alternating moves ahead and wind can push it sideways.

## What to point out on the map

![Slot 1 with van 1 in blue and van 3 in orange](city-full.png)

At move 22, point out the depot D and the five numbered stops. The movement counter counts recorded steps. Open Detailed manifest to compare arrival times.

![The same departure and move with the delay overlay](city-risk.png)

Green means at most 30% delay risk, amber means above 30% through 50%, and red means above 50%. The heights of the buildings have no effect on costs. Compare the terrain on report page 1 with the risk overlay on page 9.

## Optional chat demonstration

Type “Simulate day 5” to switch days and clear priority. Type “Reschedule after a depot outage” to add the outage. Show the updated schedule and metrics. Then ask “Delay risk in rain during rush hour?” and then “What if it's dry instead?” The first request reads risk. The second applies dry weather to Operations. The estimates were 54.3% and 31.1%. Open **Tool details** to see how the second call preserved rush hour even though the model suggested a route to stop 4. This example comes from the seven-turn test on page 8. Refresh and reopen a saved chat to show that its messages return without executing again. Use Delete chat and separately restore the settings in step 1 before leaving a shared computer.

## Technical walkthrough, 3–5 minutes

- Show how dashboard_views.py passes the city grid, risks and recorded moves to city.js. The browser draws the scene offline. Open core.py and search.py. Follow plan into OEL A*. Explain the nearest-stop distance and spanning-tree lower bound.
- In rival.py show the maximizing and minimizing branches and cutoff. Explain why pruning leaves the root score unchanged and how four features are weighted.
- In fleet.py follow MRV, shrinking domains and randomized repair. Show how the previous trip's return time constrains the next departure.
- In risk.py trace one parent configuration through counting, exact variable elimination and rejection sampling. Explain why observing rush hour makes works a less necessary explanation for a jam.
- In dispatcher.py trace propose, validate and execute. In conversation.py show how answer separates previews from changes. Follow the validated controls through chat_ui.py to app.py, where Operations reruns. In fleet.py and day.py show the priority ordering and departure wait. Table XI reports eight correct raw calls out of ten. Table XIII shows the two corrections that brought the final total to ten. Table XIV is a separate conversation. The local model generates general explanations, while the tools supply numerical results.

## Questions, 3–5 minutes

Be ready to justify the trip and charging assumptions, the effect of the naive baseline, the difference between a Wilson interval and an interval for mean daily cost, why risk need not reduce the physical bill, and how repeated delays could affect one neighbourhood. Discuss driver overrides, review of held parcels and the limits of a ten-request audit.
