"""Data models describing a Fly-in map (zones, connections, drones)."""

from pydantic import BaseModel, Field, model_validator
from typing import Optional, Literal, List


class Metadata(BaseModel):
    """Optional metadata attached to a zone.

    Attributes:
        zone: Zone type, which determines the movement cost.
        color: Optional single-word color used for visual display.
        max_drones: Maximum number of drones in the zone at once.
    """

    zone: Literal[
        "normal",
        "blocked",
        "restricted",
        "priority"
    ] = Field(default="normal")
    color: Optional[str] = Field(default=None)
    max_drones: int = Field(default=1, ge=1)

    @model_validator(mode='after')
    def check_color(self) -> "Metadata":
        """Check that the color, if given, is a single word.

        Returns:
            The validated instance.

        Raises:
            ValueError: If the color is empty or has several words.
        """
        if self.color is not None and len(self.color.split()) != 1:
            raise ValueError("Color should be a single word")
        return self


class Hub(BaseModel):
    """A zone of the map.

    Attributes:
        name: Unique zone name (no dashes, no spaces, not empty).
        x: Integer x coordinate.
        y: Integer y coordinate.
        role: Whether the zone is the start, the end, or a regular hub.
        metadata: Zone metadata, with default values when absent.
    """

    name: str
    x: int
    y: int
    role: Literal["start_hub", "end_hub", "hub"] = Field(default="hub")
    metadata: Metadata = Field(default_factory=Metadata)

    # TODO: supprimer ca
    # default_factory=Metadata veut dire : « si rien n’est fourni, appelle Metadata() pour créer un objet neuf avec ses défauts ».
    # On utilise une factory (une fonction qu’on appelle) plutôt qu’une valeur directe
    # pour que chaque hub ait son propre objet, et pas un objet partagé entre tous.

    @model_validator(mode='after')
    def check_name(self) -> "Hub":
        """Check that the zone name is valid.

        Returns:
            The validated instance.

        Raises:
            ValueError: If the name is empty or contains a dash or space.
        """
        if not self.name:
            raise ValueError("Zone name cannot be empty")
        if "-" in self.name or " " in self.name:
            raise ValueError(
                f"Zone name '{self.name}' "
                f"cannot contain dashes(-) or spaces"
            )
        return self


class Connection(BaseModel):
    """A bidirectional link between two zones.

    Attributes:
        left_hub: Name of the first zone.
        right_hub: Name of the second zone.
        max_link_capacity: Maximum drones crossing the link at once.
    """

    left_hub: str
    right_hub: str
    max_link_capacity: int = Field(default=1, ge=1)


class Map(BaseModel):
    """A complete map: number of drones, zones and connections.

    Attributes:
        nb_drones: Number of drones to route (positive).
        hubs: All zones, including the start and the end.
        connections: All links between zones.
    """

    nb_drones: int = Field(ge=1)
    hubs: List[Hub]
    connections: List[Connection]

    @model_validator(mode='after')
    def check_unique_name(self) -> "Map":
        """Check that every zone name is unique.

        Returns:
            The validated instance.

        Raises:
            ValueError: If two zones share the same name.
        """
        names = [hub.name for hub in self.hubs]
        if len(names) != len(set(names)):
            raise ValueError("The names of the hubs of the map must be unique")
        return self

    @model_validator(mode='after')
    def check_connections(self) -> "Map":
        """Check that connections are valid.

        A connection must link two known zones, must not link a zone
        to itself, and must not duplicate another one (a-b == b-a).

        Returns:
            The validated instance.

        Raises:
            ValueError: If a connection breaks one of these rules.
        """
        known: set[str] = {hub.name for hub in self.hubs}
        seen: set[tuple[str, str]] = set()
        for connect in self.connections:
            for name in (connect.left_hub, connect.right_hub):
                if name not in known:
                    raise ValueError(
                        f"Connection {connect.left_hub}-{connect.right_hub}: "
                        f"unknown zone '{name}'"
                    )
            if connect.left_hub == connect.right_hub:
                raise ValueError(
                    f"{connect.left_hub}-{connect.right_hub}: "
                    f"a connection cannot link to itself"
                )
            a, b = sorted([connect.left_hub, connect.right_hub])
            key = (a, b)
            if key in seen:
                raise ValueError(
                    f"{connect.left_hub}-{connect.right_hub} already exists"
                )
            seen.add(key)
        return self

    @model_validator(mode='after')
    def check_start_end(self) -> "Map":
        """Check that there is exactly one start and one end zone.

        Returns:
            The validated instance.

        Raises:
            ValueError: If the start or end zone count is not exactly 1.
        """
        start = 0
        end = 0
        for hub in self.hubs:
            if hub.role == "start_hub":
                start += 1
            if hub.role == "end_hub":
                end += 1
        if start != 1:
            raise ValueError("One start hub by map")
        if end != 1:
            raise ValueError("One end hub by map")
        return self

    # TODO: test zone names containing [, ] and :
    # TODO: max_drones on start/end
