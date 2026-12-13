*This project has been created as part of the 42 curriculum by mamy-and.*

# Fly-in

## Description

**Fly-in** is a drone routing and simulation system written in Python (3.10+).
Its goal is to move a fleet of drones from a single **start hub** to a single
**end hub** through a network of connected zones, in the **fewest possible
simulation turns**, while respecting every movement and capacity constraint.

The network is described in a text file and modelled as an undirected graph:

- **Zones** (nodes) have integer coordinates and optional metadata:
  - `zone`: `normal` (1 turn), `priority` (1 turn, preferred), `restricted`
    (2 turns) or `blocked` (cannot be entered);
  - `color`: any single-word string, used for the display;
  - `max_drones`: number of drones allowed in the zone at the same time
    (default 1; ignored on the start and end hubs, which have no limit).
- **Connections** (edges) are bidirectional and may define
  `max_link_capacity`, the number of drones that can use the link at the same
  time (default 1).

The simulation runs in discrete turns. At each turn, every drone can move to
an adjacent zone, start a 2-turn flight toward a restricted zone (it must then
arrive on the next turn and cannot wait on the connection), or stay in place.
Drones leaving a zone free its capacity within the same turn.

The program contains:

1. a **parser** that validates the map file and reports the line and the cause
   of any error;
2. a **simulation model** (zones, links, reservations) that enforces the zone
   and link capacities;
3. a **pathfinding / scheduling algorithm** that plans every drone to minimize
   the total number of turns;
4. a **text output** with one line per turn. Each moving drone is printed as
   `D<ID>-<zone>` when it arrives in a zone, or as
   `D<ID>-<source>-<destination>` while it is in flight on the connection
   toward a restricted zone (first turn of the 2-turn move). Drones that do
   not move during a turn are omitted;
5. a **graphical simulation** (raylib) animating the drones on the network.

### Constraints respected

- Python 3.10+, `flake8` compliant, fully typed and checked with `mypy`
  (type hints and PEP 257 docstrings everywhere).
- Fully object-oriented design.
- No graph library (`networkx`, `graphlib`, ...): all the graph logic is
  written from scratch.
- Exceptions are handled (`ParserError`, `PlannerError`) and files are opened
  with context managers, so an invalid map never crashes the program.

### Project structure

```
.
├── main.py          # entry point
├── enter.py         # interactive map selection
├── parser.py        # map file parser and validation
├── network.py       # Zone, Link, Network
├── schedule.py      # Reservations (space-time table)
├── pathfinding.py   # Planner (time-expanded A*)
├── step.py          # Step (one move of one drone)
├── output.py        # turn-by-turn text output
├── simulation.py    # graphical simulation
├── drone.py         # animated drone
├── exception.py     # ParserError, PlannerError
├── maps/            # provided maps (easy, medium, hard, challenger)
├── Makefile
├── requirements.txt
└── README.md
```

## Instructions

Requirements: Python 3.10+ (dependencies are listed in `requirements.txt`:
`raylib` for the graphical display, `flake8`, `flake8-docstrings`, `mypy`).

```bash
make install       # create .venv and install the dependencies
make run           # run main.py: choose a map in the interactive menu
make debug         # run main.py under pdb
make lint          # flake8 + mypy (mandatory flags)
make lint-strict   # flake8 + mypy --strict
make clean         # remove __pycache__, .mypy_cache, ...
make fclean        # clean + remove the virtual environment
make help		   # help with compilation
```

At startup the program lists every map found in `./maps` (grouped by
category) and asks for a number. It then prints the plan (one line per turn,
followed by the total number of turns) and opens the graphical simulation.

## Algorithm explanation

### Architecture (object-oriented)

| Module | Class(es) | Role |
|---|---|---|
| `parser.py` | `Parser` | Reads and validates the map file (errors report the line and the cause via `ParserError`). |
| `network.py` | `Zone`, `Link`, `Network` | Graph model: zones with their type, cost and capacity, bidirectional links, adjacency lists (blocked zones are filtered out). |
| `schedule.py` | `Reservations` | Space-time reservation table: who is in which zone / on which link at which turn. |
| `pathfinding.py` | `Planner` | Computes the route of every drone. |
| `step.py` | `Step` | One movement of one drone during one turn. |
| `output.py` | functions | Formats the plan: one line per turn. |
| `simulation.py`, `drone.py` | `Simulation`, `Drone` | Graphical display (raylib). |

No graph library is used: Dijkstra, A* and the priority queues (`heapq` from
the standard library) are implemented by hand.

This separation keeps responsibilities independent: the parser builds a
validated network, the planner computes and books routes, the output module
formats the plan, and the graphical simulation displays it. In particular,
pathfinding does not depend on raylib, so the planner can be tested without
opening a graphical window.

### Pathfinding: time-expanded A\*

Searching a path in the plain graph is not enough, because capacities depend
on *when* drones are in a zone. The planner therefore searches in a
**time-expanded graph**: a state is `(zone, turn)`. From a state, a drone can:

- **wait** in its zone (`turn + 1`) if the zone still has room at that turn;
- **move** to a neighbouring (non-blocked) zone. The move lasts
  `move_cost` turns of the destination (1 for `normal` / `priority`, 2 for
  `restricted`). A move toward a restricted zone is stored as two `Step`s: the
  first one is *in transit* on the connection, the second one is the arrival.
  The drone can never wait on the connection, as the subject requires.

A move is accepted only if the link has capacity during every turn of the
flight and if the destination zone has room at the arrival turn.

**Cost and heuristic.** Each turn costs `SCALE = 1000`. A tiny penalty (`+1`)
is added to every move toward a non-`priority` zone, so that among paths with
the same number of turns, the one using `priority` zones is preferred (the
penalty is far smaller than one turn, so it never changes the turn count).
The heuristic is the exact distance to the end zone computed **once** by a
Dijkstra from the end (ignoring capacities and drones). It never
over-estimates, so it is admissible and A* returns the fastest path for one
drone given the existing reservations.

### Scheduling several drones: prioritized planning

Drones are planned **one after the other** (`Planner.plan_all`). After each
search, the path is booked in the `Reservations` table; the next drone then
searches in a world where the zones and links already used are unavailable at
the corresponding turns. Consequently:

- **Distribution across several paths**: when the best route is saturated by
  the first drones, the next ones automatically find the next best route or
  wait, whichever finishes earlier.
- **Strategic waiting**: waiting is a normal action of the search, so a drone
  waits only when it is the cheapest option.
- **Conflicts and deadlocks**: a path is built against the reservations of
  all the previous drones, so the final plan is conflict-free by construction
  (zone capacity, link capacity in both directions, no entering a full zone).
  Deadlocks cannot happen since nobody ever moves without a booked future.
- **Start and end zones** have no capacity limit (`max_drones` is ignored
  there), as required by the subject.

### Complexity and memory

Let `V` be the number of zones, `E` the number of connections, `n` the number
of drones and `H = 3 * (V + n) + 20` the search horizon (maximum turn).

- Heuristic (Dijkstra, once): `O((V + E) log V)`.
- One drone (A\* on `V * H` states): `O(H * (V + E) * log(H * V))` in the
  worst case; in practice far less, since the heuristic guides the search.
- All drones: `n` times the cost above, so the program scales linearly with
  the number of drones.
- Caching: the heuristic is computed once and reused by every drone; the
  reservation table is updated incrementally. A drone's path is never
  recomputed.
- Memory: `O(V * H)` per search (best costs, parents, closed set), freed
  after each drone, plus `O(total number of steps)` for the reservations and
  the plans.

If no path exists within the horizon, a `PlannerError` is raised and the
program exits with a clear message.

### Design decisions and trade-offs

The implementation makes several deliberate choices:

- **Time-expanded A* instead of ordinary shortest-path search:** a state is
  `(zone, turn)`, so the planner can represent waiting, multi-turn movement
  and time-dependent capacity. This is more suitable for the simulation than
  searching only for a sequence of zones, but it increases the number of
  search states.
- **Dijkstra for the heuristic:** distances to the end are computed once,
  independently of drone reservations. This gives A* a reusable lower bound
  and avoids recalculating the heuristic for every drone. The trade-off is
  that the heuristic does not account for congestion or waiting.
- **Prioritized planning instead of joint multi-drone search:** drones are
  planned sequentially and each route is booked before the next search. This
  keeps the algorithm and reservation logic manageable, but makes the result
  dependent on drone order.
- **A reservation table:** future zone and link usage is recorded by turn.
  This allows capacity checks during planning rather than relying on the
  graphical simulation to detect conflicts. The trade-off is additional
  memory proportional to the number of recorded reservations.
- **A finite search horizon:** the planner bounds the search to
  `H = 3 * (V + n) + 20`. This prevents an unbounded search, but a valid route
  that needs more turns may not be discovered.

### Algorithm limitations

Prioritized planning is not a globally optimal multi-agent algorithm.
Although A* finds the best route for the current drone relative to the
reservations already booked, an earlier drone may reserve a route that would
have been more useful to the fleet as a whole. Changing the planning order can
therefore change the final makespan (the turn when the last drone arrives).

The heuristic ignores capacities and other drones. It estimates travel cost
without congestion, so it guides the search toward the destination but cannot
predict how long a drone will need to wait.

The finite search horizon can also cause a `PlannerError` even when a solution
exists beyond that horizon. Increasing the horizon may find such a solution,
but also increases search time and memory usage.

Finally, routes are planned before the simulation starts and are not
recomputed dynamically. The planner does not react to unexpected events
during execution.

These limitations are trade-offs of a sequential reservation-based approach.
A joint multi-agent pathfinding algorithm or dynamic replanning could improve
global coordination, but would require a more complex search and more
computational resources.

### Results on the provided maps

| Map | Drones | Turns | Target |
|---|---|---|---|
| easy / 01_linear_path | 2 | 4 | <= 6 |
| easy / 02_simple_fork | 4 | 4 | <= 8 |
| easy / 03_basic_capacity | 4 | 4 | <= 6 |
| medium / 01_dead_end_trap | 5 | 8 | <= 12 |
| medium / 02_circular_loop | 6 | 15 | <= 15 |
| medium / 03_priority_puzzle | 5 | 7 | <= 12 |
| hard / 01_maze_nightmare | 8 | 13 | <= 30 |
| hard / 02_capacity_hell | 12 | 16 | <= 35 |
| hard / 03_ultimate_challenge | 15 | 26 | <= 45 |
| challenger / 01_the_impossible_dream | 25 | 43 | < 45 |

## Visual representation

The simulation is displayed in a graphical window (raylib, 1280x750) opened
after the plan is computed and printed.

**What is shown**

- **Zones** are rounded squares filled with the `color` given in the map
  (green, red, yellow, blue, gray, orange, ... A zone without a color, or with
  an unknown one, is drawn in brown) and labelled with their name.
- **Connections** are drawn as lines between the zones.
- **Drones** are drawn as small quadcopters (arms, spinning propellers, a
  slight hovering movement) with their label `D<ID>`, so every drone can be
  followed individually.
- **Movements are animated** turn by turn with a smooth interpolation. A drone
  heading to a restricted zone stops half-way on the connection at the end of
  the first turn and reaches the zone at the end of the second one, which makes
  the 2-turn rule visible.
- **HUD** in the top-left corner: current turn / total turns, number of drones
  delivered / total, and the pause state.

**Controls**

| Input | Action |
|---|---|
| `SPACE` | pause / resume |
| Mouse wheel | zoom in / out |
| Left click + drag | move the view |

**Why it helps**: the colors reveal the structure of the map at a glance
(start, end, zone types), the animation makes bottlenecks, waiting drones and
the distribution of drones across several paths easy to see, and the turn
counter can be compared with the text output and the reference targets. The
text output (one line per turn) remains available in the terminal for
verification.

## Example

Map `maps/easy/02_simple_fork.txt`:

```
# Easy Level 2: Simple fork with two paths
nb_drones: 4

start_hub: start 0 0 [color=green]
hub: junction 1 0 [color=yellow max_drones=2]
hub: path_a 2 1 [color=blue]
hub: path_b 2 -1 [color=blue]
end_hub: goal 3 0 [color=red]

connection: start-junction [max_link_capacity=2]
connection: junction-path_a
connection: junction-path_b
connection: path_a-goal
connection: path_b-goal
```

Output (4 turns, one line per turn):

```
D1-junction D2-junction
D1-path_a D2-path_b D3-junction D4-junction
D1-goal D2-goal D3-path_a D4-path_b
D3-goal D4-goal
```

The `maps/medium/03_priority_puzzle.txt` map contains 3 drones. Its result should be checked against the current planner output; the performance table above records the tested result of 5 turns.

**Output format.** Each line lists the drones that move during that turn:

- `D<ID>-<zone>`: the drone arrives in `<zone>` at the end of the turn;
- `D<ID>-<source>-<destination>`: the drone is in transit on the connection
  `<source>-<destination>` toward a restricted zone. It reaches
  `<destination>` on the next turn (printed as `D<ID>-<destination>`), since
  it cannot wait on the connection.

For example, `D1-roof1-corridor` followed on the next line by
`D1-corridor` means that D1 left `roof1` toward the restricted zone
`corridor` and arrived there one turn later.

## Resources

**References**

- Dijkstra, *A note on two problems in connexion with graphs* (1959).
- D. Silver, *Cooperative Pathfinding* (2005): reservation tables and
  space-time A*.
- T. H. Cormen et al., *Introduction to Algorithms*: shortest paths, flows.
- Python documentation: `typing`, `heapq`, `dataclasses`, `pathlib`.
- PEP 8, PEP 257 (docstrings), PEP 484 (type hints).
- `flake8` and `mypy` documentation.
- raylib and its Python binding (`pyray`) documentation.

**Use of AI**

AI was used as an assistant, not as a replacement for understanding:

- to discuss and compare approaches (BFS / Dijkstra / flow-based paths versus
  time-expanded A* with reservations)

