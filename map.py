from pydantic import BaseModel, Field, model_validator
from typing import Optional, Literal, List


class Metadata(BaseModel):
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
        if self.color is not None:
            if " " in self.color.strip() or len(self.color.split()) != 1:
                raise ValueError("Color should be a single word")
        return self


class Hub(BaseModel):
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
        if "-" in self.name or " " in self.name or not self.name:
            if not self.name:
                raise ValueError("Zone name cannot be empty")
            raise ValueError(
                f"Zone name '{self.name}'"
                f"cannot contain dashes(-) or spaces"
            )
        return self


class Connection(BaseModel):
    left_hub: str
    right_hub: str
    max_link_capacity: int = Field(default=1, ge=1)


class Map(BaseModel):
    nb_drones: int = Field(ge=1)
    hubs: List[Hub]
    connections: List[Connection]

    @model_validator(mode='after')
    def check_unique_name(self) -> "Map":
        names = [hub.name for hub in self.hubs]
        if len(names) != len(set(names)):
            raise ValueError("The names of the hubs of the map must be unique")
        return self

    @model_validator(mode='after')
    def check_connections(self) -> "Map":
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
                    f"{connect.left_hub}-{connect.right_hub}: '"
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

    # Points d attentions:
    # TODO: tester Noms de zone : [, ], : autorisés
    # TODO: max_drones sur start/end
