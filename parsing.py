from typing import Any, Literal, cast
from models import Metadata, Hub, Connection, Map
from error import ParsingError, FileError
from pydantic import ValidationError


class Parser:
    """Parse a map file."""

    def __init__(self, file_path: str) -> None:
        """Initialize the parser state.

        Args:
            file_path: Path of the map file to read.
        """
        self.file_path: str = file_path
        self.nb_drones: int | None = None
        self.hubs: list[Hub] = []
        self.connections: list[Connection] = []
        self.area_seen: dict[str, Hub] = {}
        self.coords_seen: dict[tuple[int, int], str] = {}
        self.links_seen: set[tuple[str, str]] = set()
        self.nb_start: int = 0
        self.nb_end: int = 0
        self.nb_line: int = 0

    @staticmethod
    def _pydantic_msg(e: ValidationError) -> str:
        err = e.errors()[0]
        loc = ".".join(str(p) for p in err["loc"])
        if loc:
            return f"{loc}: {err['msg']}"
        return str(err["msg"])

    def _parse_nb_drones(self, clean_line: str) -> None:
        """Parsing of the number of drones"""
        if ":" not in clean_line:
            raise ParsingError(
                self.nb_line,
                "missing ':' after nb_drones"
            )
        key, raw_value = clean_line.split(":", 1)
        if key != "nb_drones":
            raise ParsingError(
                self.nb_line,
                "The first line should be: nb_drones: <x>"
            )
        if (
            not raw_value.startswith(" ")
            or len(raw_value) > 1 and raw_value[1].isspace()
        ):
            raise ParsingError(
                self.nb_line,
                "The first line should be: nb_drones: <x> "
                "(with exactly one space after ':')"
            )
        value = raw_value[1:]
        if not value:
            raise ParsingError(
                self.nb_line,
                "missing value for nb_drones"
            )
        try:
            self.nb_drones = int(value)
        except ValueError as e:
            raise ParsingError(
                self.nb_line,
                f"nb_drones must be an integer:"
                f" '{value}'"
            ) from e
        if self.nb_drones <= 0:
            raise ParsingError(
                self.nb_line,
                "nb_drones must be positive"
            )

    def _metadata_items(self, raw: str) -> list[str]:
        """Split metadata entries and reject empty or trailing entries."""
        value = raw.strip()
        if not value:
            return []
        if value.endswith(","):
            raise ParsingError(
                self.nb_line,
                "metadata must not end with a comma"
            )
        items: list[str] = []
        for part in value.split(","):
            tokens = part.split()
            if not tokens:
                raise ParsingError(
                    self.nb_line,
                    "metadata contains an empty entry"
                )
            items.extend(tokens)
        return items

    def _parse_metadata(self, role: str, raw: str) -> Metadata:
        allowed = ("zone", "color", "max_drones")
        params: dict[str, Any] = {}
        for item in self._metadata_items(raw):
            if item.count("=") != 1:
                raise ParsingError(
                    self.nb_line,
                    f"invalid metadata '{item}', expected key=value"
                )
            key, value = item.split("=")
            if key not in allowed:
                raise ParsingError(
                    self.nb_line,
                    f"unknown metadata key '{key}', "
                    f"allowed: zone, color, max_drones"
                )
            if (
                key in ("zone", "max_drones")
                and role in ("start_hub", "end_hub")
            ):
                raise ParsingError(
                    self.nb_line,
                    "start_hub and end_hub must not define "
                    "a zone type or max_drones"
                )
            if key in params:
                raise ParsingError(
                    self.nb_line,
                    f"metadata key '{key}' defined twice"
                )
            if not value:
                raise ParsingError(
                    self.nb_line,
                    f"missing value for metadata '{key}'"
                )
            if (
                key == "zone"
                and value not in (
                    "normal",
                    "blocked",
                    "restricted",
                    "priority"
                )
            ):
                raise ParsingError(
                    self.nb_line,
                    f"invalid zone '{value}', allowed: "
                    "normal, blocked, restricted, priority"
                )
            if key == "max_drones":
                try:
                    params[key] = int(value)
                except ValueError as e:
                    raise ParsingError(
                        self.nb_line,
                        f"max_drones must be an integer: '{value}'"
                    ) from e
            else:
                params[key] = value
        try:
            return Metadata(**params)
        except ValidationError as e:
            raise ParsingError(
                self.nb_line,
                f"invalid metadata: {self._pydantic_msg(e)}"
            ) from e

    def _parse_hub(self, key: str, value: str) -> None:
        value = value.strip()
        metadata_cls = Metadata()
        before = value
        if "[" in value:
            if not value.endswith("]"):
                raise ParsingError(
                    self.nb_line,
                    "metadata block must end with ']'"
                )
            before, metadata = value.split("[", 1)
            metadata = metadata[:-1]
            metadata_cls = self._parse_metadata(key, metadata)
        elif "]" in value:
            raise ParsingError(
                self.nb_line,
                "found ']' without matching '['"
            )
        fields = before.split()
        if len(fields) != 3:
            raise ParsingError(
                self.nb_line,
                "hub needs exactly 3 fields (name x y), "
                f"got {len(fields)}"
            )
        name, x, y = fields

        try:
            x_value = int(x)
            y_value = int(y)
        except ValueError as e:
            raise ParsingError(
                self.nb_line,
                "x and y must be integer: "
                f"'{x}:{y}'"
            ) from e
        role_allowed = Literal["start_hub", "end_hub", "hub"]
        role = cast(role_allowed, key)
        try:
            result = Hub(
                name=name,
                x=x_value,
                y=y_value,
                role=role,
                metadata=metadata_cls
            )
        except ValidationError as e:
            raise ParsingError(
                self.nb_line,
                f"Error in the hub creation: {self._pydantic_msg(e)}"
            ) from e
        if name in self.area_seen:
            raise ParsingError(
                self.nb_line,
                f"No duplicates, this hub already exists: {name}"
            )

        coords = (x_value, y_value)
        if coords in self.coords_seen:
            raise ParsingError(
                self.nb_line,
                f"hub '{name}' has the same coordinates as "
                f"'{self.coords_seen[coords]}' ({x_value}, {y_value})"
            )

        if key == "start_hub":
            self.nb_start += 1
        if key == "end_hub":
            self.nb_end += 1

        if self.nb_start > 1:
            raise ParsingError(
                self.nb_line,
                "start_hub defined twice"
            )
        if self.nb_end > 1:
            raise ParsingError(
                self.nb_line,
                "end_hub defined twice"
            )
        self.hubs.append(result)
        self.area_seen[name] = result
        self.coords_seen[coords] = name

    def _parse_connection(self, value: str) -> None:
        max_link_capacity = 1
        value = value.strip()
        before = value
        if "[" in value:
            if not value.endswith("]"):
                raise ParsingError(
                    self.nb_line,
                    "metadata block must end with ']'"
                )
            before, metadata = value.split("[", 1)
            metadata = metadata[:-1]
            seen_capacity = False
            for item in self._metadata_items(metadata):
                if item.count("=") != 1:
                    raise ParsingError(
                        self.nb_line,
                        f"invalid metadata '{item}', expected key=value"
                    )
                key, raw_capacity = item.split("=")
                if key != "max_link_capacity":
                    raise ParsingError(
                        self.nb_line,
                        f"unknown metadata key '{key}', "
                        f"allowed: max_link_capacity"
                    )
                if seen_capacity:
                    raise ParsingError(
                        self.nb_line,
                        f"metadata key '{key}' defined twice"
                    )
                if not raw_capacity:
                    raise ParsingError(
                        self.nb_line,
                        f"missing value for metadata '{key}'"
                    )
                try:
                    max_link_capacity = int(raw_capacity)
                except ValueError as e:
                    raise ParsingError(
                        self.nb_line,
                        "max_link_capacity must be an integer: "
                        f"'{raw_capacity}'"
                    ) from e
                seen_capacity = True
        elif "]" in value:
            raise ParsingError(
                self.nb_line,
                "found ']' without matching '['"
            )
        if not before.strip():
            raise ParsingError(
                self.nb_line,
                "missing zones after 'connection:'"
            )
        fields = before.strip().split('-')
        if len(fields) != 2:
            raise ParsingError(
                self.nb_line,
                "connection needs exactly 2 zones (zone1-zone2),"
                f" got {len(fields)}"
            )
        left_hub, right_hub = fields
        if not left_hub or not right_hub:
            raise ParsingError(
                self.nb_line,
                "connection has an empty zone name"
            )
        if left_hub not in self.area_seen:
            raise ParsingError(
                self.nb_line,
                f"The left hub doesn't exist: {left_hub}"
            )
        if right_hub not in self.area_seen:
            raise ParsingError(
                self.nb_line,
                f"The right hub doesn't exist: {right_hub}"
            )
        if left_hub == right_hub:
            raise ParsingError(
                self.nb_line,
                "Unable to connect a hub to itself"
            )
        a, b = sorted([left_hub, right_hub])
        if (a, b) in self.links_seen:
            raise ParsingError(
                self.nb_line,
                f"This connection already exists: {left_hub}-{right_hub}"
            )
        try:
            result = Connection(
                left_hub=left_hub,
                right_hub=right_hub,
                max_link_capacity=max_link_capacity
            )
        except ValidationError as e:
            raise ParsingError(
                self.nb_line,
                "Error in the connection creation: "
                f"{self._pydantic_msg(e)}"
            ) from e
        self.links_seen.add((a, b))
        self.connections.append(result)

    def _parse_line(self, clean_line: str) -> None:
        if ":" not in clean_line:
            raise ParsingError(
                self.nb_line,
                "missing ':' after variable"
            )
        key, raw_value = clean_line.split(":", 1)
        key = key.strip()
        if key == "connection":
            self._parse_connection(raw_value)
        elif key in ("hub", "start_hub", "end_hub"):
            self._parse_hub(key, raw_value)
        elif key == "nb_drones":
            raise ParsingError(
                self.nb_line,
                "nb_drones defined two times"
            )
        else:
            raise ParsingError(
                self.nb_line,
                "unrecognized variable, "
                "must be start_hub, end_hub, hub or connection"
            )

    def load_data(self) -> Map:
        """Read the file and parse its content."""
        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                for line in f:
                    self.nb_line += 1
                    clean_line = line.split("#", 1)[0].strip()
                    if not clean_line:
                        continue
                    if self.nb_drones is None:
                        self._parse_nb_drones(clean_line)
                    else:
                        self._parse_line(clean_line)
            if self.nb_drones is None:
                raise ParsingError(0, "Missing nb_drones")
            if self.nb_start == 0:
                raise ParsingError(
                    self.nb_line,
                    "Missing start_hub"
                )
            if self.nb_end == 0:
                raise ParsingError(
                    self.nb_line,
                    "Missing end_hub"
                )
            try:
                result = Map(
                    nb_drones=self.nb_drones,
                    hubs=self.hubs,
                    connections=self.connections
                )
            except ValidationError as e:
                raise ParsingError(
                    self.nb_line,
                    f"Error during Map creation: {self._pydantic_msg(e)}"
                ) from e
            return result

        except FileNotFoundError as e:
            raise FileError(f"File '{self.file_path}' not found") from e

        except PermissionError as e:
            raise FileError(
                f"Not authorized to read '{self.file_path}'"
            ) from e

        except UnicodeDecodeError as e:
            raise FileError(
                f"File '{self.file_path}' is not in UTF-8"
            ) from e

        except OSError as e:
            raise FileError(
                f"OS Error: {e}"
            ) from e
