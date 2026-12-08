*This project has been created as part of the 42 curriculum by autavern*
# FLY-IN

## Description

Fly-In plans and visualizes routes for a group of drones travelling from a start hub to an end hub through a network of connected hubs. Routes account for hub and connection capacities, travel time and other hub types:

- `normal`: standard hub; entering takes one turn.
- `restricted`: entering takes two turns.
- `priority`: preferred when route choices are otherwise tied.
- `blocked`: cannot be entered or crossed.

## Instructions

### Installation

The project uses Python, Pydantic and Pygame. From the project directory, run:

```bash
make install
```

This creates the `.venv` environment and installs the dependencies listed in the `Makefile`.

### Run the application

Open the map menu:

```bash
make run
```

Run a specific map directly:

```bash
make run ARGS="maps/easy/01_linear_path.txt"
```
or:
```bash
make run maps/easy/01_linear_path.txt
```

The menu creates one category for every subdirectory in `maps/`; the number of categories and maps is not fixed. `.txt` files placed directly in `maps/` are shown in an `OTHERS` category. The repository currently includes `easy`, `medium`, `hard` and `challenger` categories.
The program don't manage others folders or others organization of this maps folder

### Additional instructions

- Run the program in debug mode:
```bash
make debug
```

- Clean cached files from mypy and Python:
```bash
make clean
```

- Check flake8 and mypy compliance:
```bash
make lint
```

- Check flake8 and mypy compliance in strict mode:
```bash
make lint-strict
```

### Map file format

Map files are UTF-8 text files. The first non-empty, non-comment line sets the number of drones. Define the start, end and other hubs before their connections. Lines can include comments beginning with `#`.
The first line must use the form `nb_drones: <x>`, with exactly one space after the colon.

Hub declarations have the form `hub_type: name x y [metadata]`. Supported hub metadata keys are `zone`, `color` and `max_drones`.
Zone names may use any otherwise valid characters except spaces, dashes (`-`), `#`, `[` and `]`. These characters are reserved by the map syntax: `#` starts a comment, `-` separates connection endpoints, and square brackets delimit metadata. Comments may be added after a complete declaration.
Hub capacity defaults to one drone at a time, as does connection capacity. Start and end hubs have unlimited capacity and must not define `zone` or `max_drones` metadata. The planner uses the total number of drones as an effective upper bound for their capacity, since no more drones can exist.
Metadata entries may be separated by spaces or commas, and a final comma is refused.

Connections have the form `connection: hub1-hub2 [max_link_capacity=n]`. The max_link_capacity is optionnal, a connection with a capacity lower than a drone is refused.


The parser requires exactly one start and one end hub. Hub names must be unique, and each connection must reference existing hubs. Self-connections and duplicate connections are rejected, including reversed duplicates such as `a-b` and `b-a`. Hub coordinates must also be unique; this is an implementation constraint and is not required by the subject.

## Example input

```text
nb_drones: 2
start_hub: start 0 0 [color=green]
hub: waypoint 1 0 [zone=priority max_drones=2]
end_hub: goal 2 0 [color=red]
connection: start-waypoint [max_link_capacity=1]
connection: waypoint-goal
#comment
```

## Example output

The command-line runner prints the plan as one line per turn, then opens the graphical simulation. The visualizer shows the current turn and the number of drones delivered, then animates each drone along its planned route.
A path records a drone's place at each turn, including the link it is crossing.
![visualization output example](images/output.png)

If you have a folder called "maps" that contains subfolders and maps and that you run this command:
```bash
make
```
A dynamic menu will be generated and displayed. Now, you can navigate between the different maps, without restarting the project everytime:
![menu output example](images/menu.png)


## Algorithmic

The application processes a map in four stages:

1. The parser reads the text file and creates validated Pydantic models. The parser checks file syntax, while the models validate the resulting data.
2. The graph is built from the map. All hubs and connections are retained for display, but blocked hubs are excluded from traversable neighbors.
3. Breadth-first search (BFS) checks that a route from start to end exists without passing through blocked hubs.
4. Drones are planned sequentially. For each drone, BFS searches states consisting of its current hub or link and turn, while respecting the reservations of previously planned drones.

This is BFS on a time-expanded state graph: every transition in that expanded graph costs one turn, and a restricted hub is represented by an extra transit state. The planner accounts for hub and link capacities, waits when a move is not available, and takes two turns to enter a restricted hub. Priority hubs are considered first when neighbor choices are tied. Sequential planning does not guarantee a globally optimal schedule.

## Visual Representation

The visualizer displays all hubs, including blocked ones, and the planned positions of the drones. Special hubs have distinct outlines: restricted hubs are orange, priority hubs are rose, and blocked hubs are marked with a cross.
Hub colors can be set with single-word `color` metadata. Unknown color names fall back to the default hub color. The documented palette includes `green`,`blue`, `red`, `yellow`, `black`, `magenta`, `cyan`, `white`, `purple`, `brown`, `orange`, `gold`, `maroon`, `violet`, `crimson`, `dark_red`,`dark_green`, `dark_blue`, `pink` and `gray`; other names are passed to Pygame for interpretation.

Keyboard controls:

| Key | Action |
| --- | --- |
| `Space` | Play or pause |
| `Left` / `Right` | Step backward or forward |
| `Up` / `Down` | Increase or decrease playback speed |
| `R` | Restart playback |
| `Esc` / `Q` | Leave the visualization |

## Resources

### Bibliography

- [Pydantic documentation](https://docs.pydantic.dev/): data validation.
- [Pygame documentation](https://www.pygame.org/docs/): graphical interface.

### AI Usage

- AI was used to organize and document project behavior in this README.
- AI was used to help me to find the right algorithm
- AI was used to add docstrings
