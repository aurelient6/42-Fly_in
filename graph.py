from models import Hub, Connection, Map


class Graph:
    """Working structure built from a Map."""

    def __init__(self, map_data: Map) -> None:
        """Build the graph from a validated Map.

        Args:
            map_data: The parsed and validated map.
        """
        self.nb_drones: int = map_data.nb_drones
        self._hubs: dict[str, Hub] = {}
        self._adj: dict[str, list[Connection]] = {}
        start: Hub | None = None
        end: Hub | None = None
        for h in map_data.hubs:
            self._hubs[h.name] = h
            self._adj[h.name] = []
            if h.role == "start_hub":
                start = h
            elif h.role == "end_hub":
                end = h
        if start is None or end is None:
            raise ValueError("Map has no start_hub or no end_hub")
        self.start_hub: Hub = start
        self.end_hub: Hub = end
        self._connections: list[Connection] = list(map_data.connections)

        for conn in map_data.connections:
            self._adj[conn.left_hub].append(conn)
            self._adj[conn.right_hub].append(conn)

        self._neighbors: dict[str, list[str]] = {}
        for name, conns in self._adj.items():
            neigh: list[str] = []
            for conn in conns:
                other = (
                    conn.right_hub if conn.left_hub == name
                    else conn.left_hub
                )
                if self._hubs[other].metadata.zone != "blocked":
                    neigh.append(other)
            self._neighbors[name] = neigh

    def hub(self, name: str) -> Hub:
        """Return the hub with the given name.

        Raises:
            KeyError: If the hub does not exist.
        """
        if name not in self._hubs:
            raise KeyError(f"Hub '{name}' doesn't exist")
        return self._hubs[name]

    def neighbors(self, name: str) -> list[str]:
        """Return the reachable (non-blocked) neighbors of a hub.

        Raises:
            KeyError: If the hub does not exist.
        """
        if name not in self._neighbors:
            raise KeyError(f"Hub '{name}' doesn't exist")
        return list(self._neighbors[name])

    def entry_cost(self, name: str) -> int:
        """Return the turn cost to enter a hub (1 or 2)."""
        if self.hub(name).metadata.zone == "restricted":
            return 2
        return 1

    def zone_capacity(self, name: str) -> int:
        """Return how many drones a hub can hold at once.

        Start and end have no limit: nb_drones is used, since there
        can never be more drones than that.
        """
        hub = self.hub(name)
        if hub.role in ("start_hub", "end_hub"):
            return self.nb_drones
        return hub.metadata.max_drones

    def link_capacity(self, a: str, b: str) -> int:
        """Return the capacity of the connection between two hubs.

        Raises:
            KeyError: If the two hubs are not connected.
        """
        for conn in self._adj.get(a, []):
            if {conn.left_hub, conn.right_hub} == {a, b}:
                return conn.max_link_capacity
        raise KeyError(f"No connection between '{a}' and '{b}'")

    def zone_count(self) -> int:
        """Return the number of hubs."""
        return len(self._hubs)

    def link_name(self, a: str, b: str) -> str:
        """Return the link name as written in the file ("left-right").

        Raises:
            KeyError: If the two hubs are not connected.
        """
        for conn in self._adj.get(a, []):
            if {conn.left_hub, conn.right_hub} == {a, b}:
                return f"{conn.left_hub}-{conn.right_hub}"
        raise KeyError(f"No connection between '{a}' and '{b}'")

    def hubs(self) -> list[Hub]:
        """Return all hubs, blocked ones included (used for display)."""
        return list(self._hubs.values())

    def connections(self) -> list[Connection]:
        """Return all connections (used for display)."""
        return list(self._connections)
