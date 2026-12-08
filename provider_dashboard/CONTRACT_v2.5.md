# Provider Network Access and Cost: Build Contract

CAI4830C Simulation group project. Due Tue Dec 8, 2026. **Version 2.5 (Mon Dec 7, early morning)**: adopts Andy's panel seat rules. Seats come back when a member switches providers or leaves the plan, newPatient is decided when the provider is picked, and approved exceptions use no seat (see "What changed in v2.5"). Version 2.4 built David's functions, simplified the recruiting pipeline and set the optimization costs. Version 2.3 corrected parameter names to camelCase (section 0). Version 2.2 adopted Andy's eight fixes, answers Diego's six questions and Sharon's five, and resets the schedule to Dec 8.

Status on Dec 7: Prof. Weathers approved the project. The master skeleton and David's functions are in 02_Model. Andy's RL results are in 03_RL, and his test of v2.4 found the seat issues fixed below. Sharon's map prototype, dashboard sample and written summary draft are in the Drive. Diego's request flow and experiments are still to come; noon today is the cutoff to merge so we have the afternoon for runs and slides.
This file is the agreement between the four builders. If you need to change a name, a column, or a function signature, post it in the group chat first, because someone else is coding against it.

| Member | Role | Owns |
| --- | --- | --- |
| David Satizabal | Domain and data lead | Data pack, Provider status, feasible list, group exit, recruiting pipeline, validation |
| Andy Romero | RL lead | RL experiment, observation/action/reward, Q-learning, MaskablePPO, policy loading |
| Diego De La Vega | Simulation core | Member agents, care requests, appointment calendars, clinic flow, KPIs, experiments |
| Sharon Arias | 3D and dashboard | 3D views, run-screen controls, Streamlit dashboard |

## What changed in v2.5, and why

| # | Change | Raised by | Owner |
| --- | --- | --- | --- |
| 1 | `newPatient` is decided when the provider is picked, not when the request is created: `newPatient = (r.provider != member.assignedProvider)`, set in step 4 of section 4. A member routed or re-routed to a provider other than their own is a new patient there and needs a seat. | Andy | Diego |
| 2 | Seats come back. New `Provider.releasePanelSeat()` (`panelSeatsLeft++`). When a booking moves a member to a new provider, the old provider gets the seat back if it is still active (step 5). When a member enters `Disenrolled`, their provider gets the seat back if it is still active, and `assignedProvider` becomes null. A request still in flight for a member who has disenrolled books without taking a seat. Without this rule, members use up seats that never return and smart routing looks useless or harmful under growth. | Andy | David (function), Diego (calls) |
| 3 | An approved exception is a one-off visit. It books with `book(apptDay, false)` and leaves `assignedProvider` unchanged (step 9). Under v2.4 about 20 providers ended the year with negative seats. | Andy | Diego |
| 4 | Every run prints `Providers with negative panel seats: N` at the end. It must be 0. | David | Diego |

## What changed in v2.4, and why

| # | Change | Who it affects |
| --- | --- | --- |
| 1 | The recruiting pipeline uses one `overlap` Delay of `max(rest of contracting, credentialing)` instead of Split and Combine. Same total time, fewer blocks. It starts with an **Enter** block, not a Source. | David |
| 2 | New `HealthPlan.recordEscalation(Member m)`. **Diego: call `plan.recordEscalation(agent.member)` in the On enter of the `escalation` Queue.** Gap detection counts these calls. | Diego |
| 3 | New `HealthPlan.openRecruitCase(String specialty, int zip)`, returns boolean. Gap detection calls it; you can call it from a button for demos. | Sharon (optional button) |
| 4 | Provider status lives in variables: `active`, `acceptingNew`, `panelSeatsLeft`, and new `boolean recruiting` (true while a recruit case is open). `hasPanelSeat()` is now `active && acceptingNew == 1 && panelSeatsLeft > 0`. Sharon can color the 3D map from these. | Sharon, Diego |
| 5 | `milesTo` returns 9999 when no miles row exists, so that provider fails the distance check. | Andy, Diego |
| 6 | Optimization costs are set: $84,500 per analyst per year, $1,050 per activated recruit, $25 per extra appointment slot (assumptions, section 7). | Diego |
| 7 | Main must name the booking Delay `untilAppointment` and the re-route Enter `reroute`, because `triggerGroupExit` calls them by name. | Diego |

## What changed in v2.2, and why

| # | Change | Raised by | Owner |
| --- | --- | --- | --- |
| 1 | A provider also qualifies in `feasibleProviders` without a free seat when the member is already on its panel (`member.assignedProvider == p`). Existing patients are not new patients. | Andy | David |
| 2 | `panelSeatsLeft` starts at `new_panel_seats` minus the members seated on that provider on day one. 203 of 265 in-network providers start with 0 seats, which is why change 1 matters. | Andy | David |
| 3 | A recruit activates with `panelSeatsLeft = recruit_seats` for its specialty (new column in the `standards` table: the median seats of in-network providers of that specialty). | Andy | David |
| 4 | Patience is checked **before** `book()`. A member who gives up books nothing. | Andy | Diego |
| 5 | Q-learning uses a small state computed in Python: number of valid slots, need tier, and which slot has the earliest appointment. | Andy | Andy |
| 6 | Optimization keeps `recruitSuccess` fixed at 0.6 and minimizes total cost, subject to realized access of at least 90% after the group exit. | Andy | Diego |
| 7 | New `backgroundShare` (default 0.8): the share of appointment slots already taken by patients outside our 600-member sample. Without it, calendars sit 2 to 4% booked and no routing policy matters. | Andy | David (value), Diego (calendar) |
| 8 | `realized_access` scores every request once, including requests stuck in the escalation queue (rule in section 8). | Andy | Diego |
| 9 | A group exit re-routes only requests with a future booking at a leaving provider, as the same CareRequest with its original `requestDay`. Other panel members just lose their assigned provider. | Andy, Diego | David |
| 10 | Waits are counted in **business days**. `routineWaitDays` = 30 business days, from 42 CFR 422.112(a)(6)(i)(C). Day 0 is the first day of `startMonth` in 2027 (Jan 1, 2027 is a Friday). | Andy, Sharon, Diego | Diego |
| 11 | Weekly appointment slots are spread across Mon to Fri instead of landing on Monday. | Diego | Diego |
| 12 | `book(int day)` becomes `book(int day, boolean newPatient)`. Only a new patient uses a panel seat. | Diego | Diego |
| 13 | The request flow starts with an **Enter** block instead of a Source, so the member creates its own CareRequest. A second Enter block, `reroute`, takes requests sent back by a group exit. | Diego | Diego |
| 14 | New `HealthPlan.nearestAnyProvider(Member m, int today)` for approved exceptions. | Diego | David |
| 15 | New policy `EARLIEST_SLOT` (route to the provider with the earliest appointment) is a second baseline. In Andy's Python model it matches the RL policies, which is a finding, not a failure. | Andy | Andy |
| 16 | Language is dropped from the equity check because the members file has no language column. Equity is measured by need tier only. | Andy | Everyone |
| 17 | `monte_carlo.csv` and `compare_runs.csv` add `realized_access_higher` and `realized_access_standard`. New `scenario_settings.csv` with fixed scenario names. | Sharon | Diego |

## 0. Ground rules

- Time unit: **days**. Day 0 is the first day of `startMonth` in **2027** (default January; Jan 1, 2027 is a Friday). Baseline run stops at day 365. RL training episodes stop 90 days after the start.
- **Waits are business days** (Monday to Friday; holidays are not modeled). Use `main.isBusinessDay(day)` and `main.businessDaysBetween(fromDay, toDay)` for every wait. `routineWaitDays` = 30 business days, the routine and preventive care standard in 42 CFR 422.112(a)(6)(i)(C). Label it "business days" on every slider, chart and slide.
- Random seed: **42** for the baseline run.
- Distance: 1 grid cell = 1 mile. Travel miles come from the CSV tables, never from straight-line distance.
- Library: **Process Modeling Library only** (no Pedestrian, Rail, Road, Fluid). This keeps us clear of the PLE 5-hour model time limit.
- Agent types: 6 of the 10 PLE allows (Main, Member, Provider, HealthPlan, CareRequest, RecruitCase).
- Day-one checks (from the AI Part 1 planner on this network): 537 of 600 members seated, 4.01 average miles, 22 unseated with no in-network provider in range, 41 unseated because nearby providers are full.
- **Equity** is measured by `need_tier` only (higher vs standard). The members file has no language column, so language is not part of the equity claim.
- **Cost is never a decision input.** `visit_cost_usd` is only summed into the cost KPI. It is not in the feasible list, the RL observation, the action mask, or the reward.
- Database logging off on every statistics element.
- **Names (corrected Dec 6, v2.3):** AnyLogic turns each `snake_case` database column into a `camelCase` agent parameter. **In Java, always use the camelCase name.** The database columns (and SQL queries) keep `snake_case`. Columns that clash with SQL words were renamed in the data: `group` is `group_name`, `row`/`col` are `grid_row`/`grid_col`, `value` is `target_value`. Where this contract writes a column name in a rule, use the parameter name from this table in code:

  | Column | Provider parameter | | Column | Member parameter |
  | --- | --- | --- | --- | --- |
  | provider_id | providerId | | member_id | memberId |
  | group_name | groupName | | grid_row / grid_col | gridRow / gridCol |
  | grid_row / grid_col | gridRow / gridCol | | plan_type | planType |
  | network_status | networkStatus | | need_specialty | needSpecialty |
  | in_network | inNetwork | | chronic_conditions | chronicConditions |
  | accepting_new | acceptingNew | | need_tier | needTier |
  | open_hour / close_hour | openHour / closeHour | | start_provider_id | startProviderId |
  | panel_capacity / panel_size | panelCapacity / panelSize | | start_miles | startMiles |
  | new_panel_seats | newPanelSeats | | (zip, age stay the same) | |
  | new_appts_per_week | newApptsPerWeek | | | |
  | (zip, city, lat, lon, plans, specialty, name, recruitable, excluded, languages stay the same) | | | | |
- One master .alp file. Each person builds their part in their own copy of the skeleton, without renaming or deleting skeleton names, then David copies the pieces into the master on Monday.

## 1. Data pack (`data/`)

Built by `build_pack.py` from the AI/MI repo (seed 42). Providers, office locations, specialties, languages and accepting-new-patients come from the public Humana Healthy Horizons and Sunshine Health Medicaid directories (FHIR Plan-Net, pulled Nov 29, 2026), with real names and NPIs removed. Excluded providers come from the OIG LEIE list. The map is a real 1-mile grid from Fort Lauderdale to Homestead (Census TIGER water and ZCTA centers). Members, panel sizes, seats and office hours are still made up. Which providers our plan contracts with is a seeded 80% of the market. Load each CSV into the AnyLogic built-in database (Database > Import data) with the table name shown.

| File | Rows | Table name | Key columns | Used by |
| --- | --- | --- | --- | --- |
| providers.csv | 364 | providers | provider_id, specialty, group_name, zip, lat, lon, grid_row, grid_col, network_status, in_network, accepting_new, recruitable, excluded, new_panel_seats, new_appts_per_week | Provider population |
| members.csv | 600 | members | member_id, zip, grid_row, grid_col, plan_type, need_specialty, need_tier, start_provider_id | Member population |
| miles_member_provider.csv | 69,338 | miles_mp | member_id, provider_id, miles | feasibleProviders() for starting members |
| miles_zip_provider.csv | 5,824 | miles_zp | zip, provider_id, miles | feasibleProviders() for members who join later |
| zips.csv | 16 | zips | zip, grid_row, grid_col, area, spawn_weight | Where new members appear |
| access_standards.csv | 7 | standards | specialty, max_miles, routine_wait_days, visit_cost_usd, recruit_seats | Standards, cost KPI, seats for a new recruit |
| groups.csv | 16 | groups | group_name, providers, in_network, members_seated_day1 | Exit scenarios (Pinecrest: 17 in network; Westchester: 35, the largest) |
| county_grid.csv | 57 x 30 | (not imported) | 0 = open, 1 = water | 3D map layout |
| canal_cells.csv | 95 | (not imported) | row, col | 3D map (canals drawn, still passable) |
| grid_meta.json | 1 | (not imported) | lat/lon of the grid edges | Placing lat/lon on the 3D map |
| calibration_targets.csv | 5 | calibration | metric, target_value | Day-one checks |
| validation_benchmarks.csv | 3 | (not imported) | metric, value, url | Validation section of the report |

Notes:
- `need_tier` is `higher` when a member has 3 or more chronic conditions (80 members), else `standard` (520). It is used for the equity check, never to restrict care.
- `in_network = 1` for 265 providers. `recruitable = 1` marks the 65 not-contracted providers: they are the recruiting pool. `excluded = 1` marks the 34 OIG LEIE providers: never in network, never recruited.
- `new_appts_per_week` (5 for primary care, 3 for specialists) is an **assumption** to calibrate.
- `routine_wait_days` (30) is in **business days** (42 CFR 422.112). `visit_cost_usd` is an **assumption** for the cost KPI only.
- `recruit_seats`: cardiology 1, dermatology 5, endocrinology 7, ob-gyn 3, orthopedic surgery 5, primary care 3, psychiatry 1 (median `new_panel_seats` of in-network providers of that specialty, rounded up).

## 2. Agent types

### Member (Diego)
- Parameters from `members`, in camelCase (see section 0) from the columns: member_id, zip, grid_row, grid_col, age, plan_type, need_specialty, chronic_conditions, need_tier, start_provider_id, start_miles.
- Variables: `Provider assignedProvider`, `int patienceDays` (drawn per member, see Parameters), `boolean joinedLater`.
- Statechart **Care**: `Healthy` -> `NeedsCare` (rate by need tier) -> `Waiting` (appointment booked) -> `InVisit` -> `Healthy`.
  - `NeedsCare` -> `Escalated` when no feasible provider. `Escalated` -> `Waiting` if an exception is approved, otherwise -> `UnmetNeed` -> `Healthy`.
  - `Waiting` -> `GaveUp` when the booked wait passes `patienceDays` (the member goes out of network). `GaveUp` -> `Healthy`.
- Statechart **Enrollment**: `Enrolled` -> `Disenrolled` at the monthly leave rate. **v2.5:** the `Disenrolled` entry action sets `enrolled = false`, gives the seat back with `assignedProvider.releasePanelSeat()` if `assignedProvider` is not null and still active, then sets `assignedProvider = null`.

### Provider (status by David, calendar by Diego)
- Parameters from `providers`.
- Variables: `boolean active` (in network and not left), `int panelSeatsLeft` (starts at `new_panel_seats` minus the members seated on it on day one; set in Main's startup), `int[] booked = new int[460]` (our members' appointments per day), `int[] background = new int[460]` (slots taken by patients outside the sample, filled at startup).
- Variable `boolean recruiting` (David): true while a recruit case is open for this provider, so it can't be recruited twice.
- **Status (v2.4):** there is no Network statechart. Read status from the variables: left network or not contracted = `!active`; being recruited = `recruiting`; accepting = `hasPanelSeat()`; panel full = `active && panelSeatsLeft == 0`.

### HealthPlan (David), one agent in Main
- Holds the feasible list, the escalation queue, the group exit event, and the recruiting pipeline.

### CareRequest (Diego), the entity in the flowcharts
- Fields: `Member member`, `String specialty`, `int requestDay`, `Provider provider`, `int apptDay`, `int miles`, `String policy`, `int decisionId`, `boolean newPatient`, `boolean scored` (set when the request is counted in realized_access).

### RecruitCase (David), the entity in the recruiting pipeline
- Fields: `String specialty`, `int zip`, `Provider candidate`, `double openedDay`, `double outreachDays`, `double contractDays`, `double credDays`, `double credStartShare`.

## 3. Shared functions (exact signatures)

| Agent | Signature | Owner | What it does |
| --- | --- | --- | --- |
| Provider | `boolean isActive()` | David | true when in network and not LeftNetwork |
| Provider | `boolean hasPanelSeat()` | David | `active && acceptingNew == 1 && panelSeatsLeft > 0` |
| Provider | `void takePanelSeat()` | David | `panelSeatsLeft--`, moves to PanelFull at 0 |
| Provider | `void releasePanelSeat()` | David | **v2.5.** `panelSeatsLeft++`. Called when a member leaves this provider's panel (switches providers or disenrolls) and the provider is still active |
| Provider | `int dailySlots(int day)` | Diego | 0 on weekends. On weekdays, slot k of the week (k = 0 to n-1, n = round(new_appts_per_week x apptsPerWeekScale)) goes to weekday floor((k + 0.5) x 5 / n), Monday = 0. For n = 3 that is Mon, Wed, Fri |
| Provider | `int nextOpenDay(int fromDay)` | Diego | First business day after fromDay with `booked[d] + background[d] < dailySlots(d)`, or -1 if none in the next 90 days |
| Provider | `void book(int day, boolean newPatient)` | Diego | `booked[day]++`; calls `takePanelSeat()` only when `newPatient` is true |
| HealthPlan | `int milesTo(Member m, Provider p)` | David | Looks up miles_mp, or miles_zp for members who joined later. Returns 9999 if no row exists |
| HealthPlan | `List<Provider> feasibleProviders(Member m, int today)` | David | Keeps active providers with the right specialty, `milesTo <= max_miles`, and `nextOpenDay(today) != -1`, that either have a panel seat (`hasPanelSeat()`) or already have this member on their panel (`m.assignedProvider == p`). Sorts by miles, then provider_id. Returns the first **5** |
| HealthPlan | `Provider nearestAnyProvider(Member m, int today)` | David | For an approved exception: the nearest active in-network provider of the right specialty with `nextOpenDay(today) != -1`, ignoring the distance standard and panel seats. Returns null if none |
| HealthPlan | `Provider route(CareRequest r)` | Andy (Diego wires it in) | Gets the feasible list. Empty list: returns null and the request escalates. Otherwise picks by `policy`: BASELINE = index 0 (nearest), EARLIEST_SLOT = the earliest `nextOpenDay`, ties to the nearest, RL_TRAINING = `takeAction`, QTABLE = lookup, PPO = ONNX |
| HealthPlan | `void triggerGroupExit(String group, int day)` | David | Sets every provider in the group to LeftNetwork. For each CareRequest in `untilAppointment` whose provider is leaving: frees the booking (`booked[apptDay]--`), removes it with `untilAppointment.remove(r)`, clears `r.provider` and `r.apptDay`, and sends it to the `reroute` Enter block with its original `requestDay`. Members on a leaving provider's panel get `assignedProvider = null` and are **not** sent to NeedsCare |
| HealthPlan | `void recordEscalation(Member m)` | David (Diego calls it) | Counts one escalation for `m.needSpecialty` and `m.zip`. Called in the On enter of the `escalation` Queue |
| HealthPlan | `boolean openRecruitCase(String specialty, int zip)` | David | Picks the nearest provider to `zip` with `recruitable == 1`, `excluded == 0`, `!active`, `!recruiting` and the right specialty (ties to the lower provider_id). Sets `recruiting = true`, creates a RecruitCase and sends it into the pipeline. Returns false if no candidate is left |
| Main | `boolean isBusinessDay(int day)` | Diego (in the skeleton) | true Monday to Friday, using `LocalDate.of(2027, startMonth, 1).plusDays(day)` |
| Main | `int businessDaysBetween(int fromDay, int toDay)` | Diego (in the skeleton) | Business days after fromDay up to and including toDay |

## 4. Care request flow (Diego, in Main or HealthPlan)

1. **Enter** `requests`: when a Member enters NeedsCare, it creates a CareRequest (sets `member`, `specialty`, `requestDay`) and calls `requests.take(r)`. `newPatient` is set later, in step 4 (v2.5).
2. **Delay** `intake`: 1 day (plan intake).
3. **SelectOutput** `hasFeasible`: true if `feasibleProviders(member, today)` is not empty.
4. True branch: **Delay** `route` (0 days): calls `route(r)`, sets `r.provider`, `r.apptDay = provider.nextOpenDay(today)` and **`r.newPatient = (member.assignedProvider != r.provider)`** (v2.5). Nothing is booked yet.
5. **SelectOutput** `waitsOk`: if `businessDaysBetween(r.requestDay, r.apptDay) > member.patienceDays`, go to **Sink** `gaveUp` (nothing was booked). Otherwise (v2.5): the member joins the new panel only when `r.newPatient && member.enrolled`. Call `r.provider.book(r.apptDay, joins)`. If the member joins, the old provider (if any, different and still active) gets `releasePanelSeat()`, and `member.assignedProvider = r.provider`. Then continue.
6. **Delay** `untilAppointment`: `apptDay - today` days.
7. **Delay** `visit`: 1 day. Then **Sink** `seen` (adds visit_cost_usd to the cost tally).
8. **Enter** `reroute`: requests sent back by a group exit come in here and go straight to step 3, keeping their original `requestDay`.
9. False branch of step 3: **Queue** `escalation` (On enter: `plan.recordEscalation(agent.member);`) -> **Service** `networkReview` with **ResourcePool** `networkAnalysts` (triangular 1, 3, 7 days) -> **SelectOutput** `exceptionApproved` (probability parameter) -> `seen` path at `nearestAnyProvider(member, today)` (an out-of-standard visit, a miss for realized access). **v2.5:** it books with `book(apptDay, false)` and leaves `assignedProvider` unchanged, because an exception is a one-off visit, not joining the panel. If the exception is not approved, or `nearestAnyProvider` returns null, the request goes to **Sink** `unmetNeed`.

## 5. Network changes (David, in HealthPlan)

1. **Group exit**: an Event at `exitDay` (default day 120) calls `triggerGroupExit(exitGroup, exitDay)` (rules in section 3: only booked requests are re-routed, with their original request date). `exitGroup` defaults to "Pinecrest Medical Group" (17 in-network providers, 40 members seated on day one). The worst-case scenario uses "Westchester Medical Group" (35 in network).
2. **Gap detection**: a cyclic Event `gapCheck`, first at day 30, then every 30 days. For each specialty, if escalations since the last check > `gapThreshold`, it finds the ZIP code with the most of those escalations and calls `openRecruitCase(specialty, thatZip)`. Then both counts reset. One recruit case per specialty per check.
3. **Recruiting timeline** (from Provider Relations experience):

   | Step | Days | Starts when |
   | --- | --- | --- |
   | Outreach | uniform(1, 10) | The recruit case opens |
   | Contracting | uniform(15, 30) | Outreach is finished |
   | Credentialing | uniform(15, 20) | Partway through contracting, usually around halfway: `credStartShare` = triangular with min 0.25, mode 0.5, max 1.0 per case (AnyLogic call: `triangular(0.25, 1.0, 0.5)`, because its order is min, max, mode). It depends on how urgently the provider is needed and how fast the credentialing documents come in. |
   | Slippage | uniform(0, 15) | Weekends, holidays, PTO and document chasing, added before activation |
   | Activation | when contracting, credentialing and slippage are done, and **never later than day 60** after the case opened | |

   Total time from case open to activation = outreach + max(contracting, credStartShare x contracting + credentialing) + slippage, capped at 60 days. This matches Provider Relations experience: the fastest possible case is about 20 days, most land between about 22 and 60 (median about 43), and 60 days is a hard maximum.

4. **Recruiting pipeline** (Process Modeling Library, in HealthPlan, simplified in v2.4). Every block has Agent type RecruitCase; every Delay has Maximum capacity checked.
   1. **Enter** `recruitCases`: `openRecruitCase` creates the case, sets `openedDay = time()`, `outreachDays = uniform(outreachMin, outreachMax)`, `contractDays = uniform(contractMin, contractMax)`, `credDays = uniform(credMin, credMax)`, `credStartShare = triangular(0.25, 1.0, 0.5)`, and calls `recruitCases.take(rc)`.
   2. **Delay** `outreach`: `agent.outreachDays`.
   3. **SelectOutput** `agrees`: probability `recruitSuccess`. False -> **Sink** `declined` (`candidate.recruiting = false`).
   4. **Delay** `contracting`: `agent.contractDays * agent.credStartShare` (contracting done before credentialing starts).
   5. **Delay** `overlap`: `max(agent.contractDays * (1 - agent.credStartShare), agent.credDays)` (the rest of contracting and all of credentialing run side by side; the case waits for the longer one).
   6. **Delay** `slippage`: `min(uniform(slipMin, slipMax), max(0, maxOnboardDays - (time() - agent.openedDay)))`. Keeps every case at or under 60 days.
   7. **Sink** `activated`: the candidate gets `active = true`, `acceptingNew = 1`, `recruiting = false`, and `panelSeatsLeft` = `recruit_seats` for its specialty. It keeps its own `new_appts_per_week` slots.
5. All recruiting ranges are sliders and are varied in sensitivity analysis.

## 6. Reinforcement learning (Andy)

- **Decision point**: inside `route()`, only when the feasible list has 2 or more providers (with 1, there is no choice). Code: `if (inRLTraining) ExperimentReinforcementLearning.takeAction(this);`
- **Observation** (23 numbers, this exact order):
  - For each of the 5 list slots (0 to 4): `valid` (1 or 0), `miles / max_miles`, `businessDaysBetween(today, nextOpenDay) / routineWaitDays`, `panelSeatsLeft / max(1, new_panel_seats)`. Empty slots are all 0.
  - Then: `need_tier` (1 = higher), `dayInEpisode / 90`, `escalationQueueSize / 50`.
- **Action**: integer 0 to 4, the list slot. The mask equals the 5 `valid` flags.
- **Reward** (added up between decisions):
  - At booking: `-(0.5 * miles / max_miles + 1.0 * waitBusinessDays / routineWaitDays)`.
  - When a routed member gives up: `-2`.
  - When any request escalates: `-1`.
  - Cost is not in the reward.
- **Configuration** (set by Python each episode): `seed`, `startMonth` (1 to 12), `growthPct`, `exitOn` (true/false), `exitDay`.
- **Start**: load day-one panels, fill the background bookings (each provider-day gets Binomial(dailySlots, backgroundShare) slots taken, drawn from its own random stream so the same seed gives the same calendars under every policy), run 14 days on BASELINE as a warm-up, then hand control to RL.
- **Stop**: 90 days after the warm-up.
- **Policies compared**: BASELINE (nearest), EARLIEST_SLOT (earliest appointment, a second rule-based baseline), Q-learning, MaskablePPO (sb3-contrib). The same 200 seeds are used for evaluation.
- **Q-learning state** (computed in Python from the 23 numbers, about 60 states): number of valid slots (1 to 5), need tier (2 values), and which slot has the earliest appointment (0 to 4).
- **Reading the result**: if the RL policies tie EARLIEST_SLOT, report it as a finding. The learned policies discover the earliest-appointment rule without being told it, and routing alone cannot add capacity, so the recovery after a group exit depends on recruiting and slots, not on routing.
- **Equity rule**: a policy that widens the realized-access gap between higher and standard need members compared with BASELINE is rejected.

## 7. Parameters (sliders and experiment inputs)

| Name | Default | Range | Owner | Note |
| --- | --- | --- | --- | --- |
| startMonth | 1 | 1 to 12 | Diego | |
| growthPct | 0 | 0 to 30 | Diego | Annual enrollment growth |
| leaveRatePerMonth | 0.01 | 0 to 0.03 | Diego | Assumption |
| requestRateStandard | 2 per year | 1 to 4 | Diego | Assumption, calibrate |
| requestRateHigher | 4 per year | 2 to 8 | Diego | Assumption, calibrate |
| patienceMin / patienceMax | 20 / 60 | | Diego | Business days; each member draws uniform(patienceMin, patienceMax). Assumption |
| routineWaitDays | 30 | 7 to 45 | Diego | **Business days**, 42 CFR 422.112. Slider |
| backgroundShare | 0.8 | 0 to 0.95 | David (value), Diego (calendar) | Share of slots taken by patients outside the sample. Calibrate |
| apptsPerWeekScale | 1.0 | 0.5 to 2.0 | Diego | Multiplies new_appts_per_week |
| networkAnalysts | 2 | 1 to 5 | David | |
| exceptionApproved | 0.5 | 0 to 1 | David | Assumption |
| exitOn / exitDay / exitGroup | false / 120 / Pinecrest Medical Group | Pinecrest, Westchester | David | |
| gapThreshold | 5 | 1 to 20 | David | Escalations per 30 days |
| recruitSuccess | 0.6 | 0.2 to 1 | David | Assumption. **Fixed at 0.6 in the optimization** (the plan can't control it) |
| outreachMin / outreachMax | 1 / 10 | | David | Days, uniform |
| contractMin / contractMax | 15 / 30 | | David | Days, uniform, starts after outreach |
| credMin / credMax | 15 / 20 | | David | Days, uniform |
| credStartShare | triangular(0.25, 0.5, 1.0) per case | | David | Share of contracting done when credentialing starts |
| slipMin / slipMax | 0 / 15 | | David | Days of slippage (weekends, holidays, PTO) |
| maxOnboardDays | 60 | | David | Hard cap from case open to activation |
| policy | BASELINE | BASELINE, EARLIEST_SLOT, QTABLE, PPO | Andy | |
| analystCostPerYear | 84500 | | David | Optimization cost, dollars per analyst per year. Assumption (a public-data estimate, not plan figures) |
| recruitCost | 1050 | | David | Optimization cost, dollars per activated recruit (outreach, contracting and credentialing work). Assumption |
| slotCostPerAppt | 25 | | David | Optimization cost, dollars per extra appointment slot opened by apptsPerWeekScale above 1.0. Assumption |

**Optimization (OptQuest, 7 decision variables or fewer):** decision variables `apptsPerWeekScale`, `networkAnalysts`, `gapThreshold`. Objective: minimize total cost = `networkAnalysts x analystCostPerYear + recruits activated x recruitCost + extra slots x slotCostPerAppt`. Constraint: realized access of at least 90% from the group exit to the end of the run (scenario `exit_pinecrest`). `recruitSuccess` stays at 0.6. Recruits activated = `plan.recruitsActivated`. Extra slots = the sum over active providers and run weeks of `round(new_appts_per_week x apptsPerWeekScale) - new_appts_per_week`, counted only when positive. Example: 2 analysts, 3 recruits and 2,000 extra slots cost 2 x 84,500 + 3 x 1,050 + 2,000 x 25 = $222,150.

## 8. Output files (Sharon builds the dashboard on these)

Write with a FileWriter or Excel at the end of each run into `outputs/`. Columns are fixed.

**kpi_monthly.csv** (one row per run per month)
`run_id, scenario, policy, seed, month, members, requests, geo_adequacy, appt_availability, realized_access, realized_access_higher, realized_access_standard, avg_wait_days, avg_miles, gave_up_rate, escalations, unmet_need, utilization, cost_per_member_month, active_providers, recruits_activated`

KPI definitions (the three kinds of access in the reply to Prof. Weathers):
- `geo_adequacy`: share of members with at least one active in-network provider of their specialty within max_miles (ignores seats and slots).
- `appt_availability`: share of members with at least one such provider that also has a panel seat and an open appointment within routineWaitDays.
- `realized_access`: each request is scored once. A request seen within `max_miles` and `routineWaitDays` (business days) counts as a success in the month of its visit. Any other request counts as a miss in the month of the earlier of its end date or the day it passes `requestDay` + `routineWaitDays` business days, whether or not it has ended (so requests stuck in the escalation queue count). The same rule applies to `realized_access_higher`, `realized_access_standard` and the optimization constraint.
- `avg_wait_days`: business days. `utilization`: (our bookings + background bookings) / slots.

**requests_log.csv** (one row per care request)
`run_id, request_id, member_id, need_tier, specialty, request_day, outcome, provider_id, miles, wait_days, policy`
`outcome` is one of: seen, gave_up, escalated_seen, unmet.

**rl_training_log.csv** (Andy)
`policy, episode, seed, total_reward, realized_access, avg_wait_days, avg_miles, gave_up_rate`

**experiments/** (Diego)
- monte_carlo.csv: `scenario, policy, seed, realized_access, realized_access_higher, realized_access_standard, avg_wait_days, gave_up_rate, escalations, cost_per_member_month`
- sensitivity.csv: `parameter, value, realized_access_mean, realized_access_p05, realized_access_p95`
- compare_runs.csv: same columns as monte_carlo.csv
- optimization.csv: `iteration, apptsPerWeekScale, networkAnalysts, gapThreshold, recruitSuccess, total_cost, realized_access_after_exit, feasible` (recruitSuccess is always 0.6)
- calibration.csv: `metric, target, model_value`

**scenario_settings.csv** (Diego owns it; the `scenario` names in every output must match it exactly)
`scenario, description, exitOn, exitGroup, exitDay, growthPct, backgroundShare`

| scenario | What changes |
| --- | --- |
| baseline | No exit, no growth |
| exit_pinecrest | Pinecrest Medical Group (17 in network) leaves on day 120 |
| exit_westchester | Westchester Medical Group (35 in network, the largest) leaves on day 120 |
| growth_20 | Enrollment grows 20% over the year |
| exit_pinecrest_growth_20 | Both at once |

## 9. Who does what, by day (reset Dec 7)

| Day | David | Andy | Diego | Sharon |
| --- | --- | --- | --- | --- |
| Mon 12/7 morning | Post v2.5. Add `releasePanelSeat()` to Provider in the shared copy, with the recruiting fixes. | Rerun the Python model with both seat fixes and share the numbers so the AnyLogic results have something to compare against. Put the training script in 03_RL. | Share where the model stands by **noon**. Apply the v2.5 booking rules (steps 1, 4, 5, 9 and Disenrolled). | Slides: problem, approach, design. Update the summary draft to v2.5 (there is no Network statechart). |
| Mon 12/7 afternoon | Merge into the master, baseline run, day-one checks. Rerun the experiments on the fixed model. | QTABLE lookup code for `route()` if time allows. RL slides. | Monte Carlo, sensitivity, compare runs, optimization. Final experiment CSVs. | Dashboard on real outputs. Results slides. Group rehearsal in the evening. |
| Tue 12/8 | Written summary (2 to 3 pages), AI use statement, zip, submit by noon. Hard deadline 5:30 pm. | Final RL numbers into slides. | Final experiment numbers into slides. | Final deck. |
