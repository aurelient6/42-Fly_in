import sys
from models import Metadata, Hub, Connection
#Map
from parsing_error import ParsingError
from file_error import FileError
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
        self.hubs: list = []  # TODO list[Hub]
        self.connections: list = []  # TODO list[Connection]
        self.area_seen: dict = {}  # TODO dict[str, Hub]
        self.links_seen: set[tuple[str, str]] = set()
        self.nb_start: int = 0
        self.nb_end: int = 0
        self.nb_line: int = 0

    def _parse_nb_drones(self, clean_line: str) -> None:
        if ":" not in clean_line:
            raise ParsingError(
                self.nb_line,
                "missing ':' after nb_drones"
            )
        key, raw_value = clean_line.split(":", 1)
        if key.strip() != "nb_drones":
            raise ParsingError(
                self.nb_line,
                "The first line should be: nb_drones: <x>"
            )
        if not raw_value.strip():
            raise ParsingError(
                self.nb_line,
                "missing value for nb_drones"
            )
        try:
            self.nb_drones = int(raw_value.strip())
        except ValueError:
            raise ParsingError(
                self.nb_line,
                f"nb_drones must be an integer:"
                f" '{raw_value.strip()}'"
            )
        if self.nb_drones <= 0:
            raise ParsingError(
                self.nb_line,
                "nb_drones must be positive"
            )

    def _parse_metadata(self, raw: str) -> Metadata:
        allowed = ("zone", "color", "max_drones")
        params: dict[str, str | int] = {}
        for item in raw.split():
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
            if key == "max_drones":
                try:
                    params[key] = int(value)
                except ValueError:
                    raise ParsingError(
                        self.nb_line,
                        f"max_drones must be an integer: '{value}'"
                    )
            else:
                params[key] = value
        try:
            return Metadata(**params)
        except ValidationError as e:
            raise ParsingError(
                self.nb_line,
                f"invalid metadata: {e.errors()[0]['msg']}"
            )

    def _parse_hub(self, key: str, value: str) -> None:
        value = value.strip()
        metadata_cls = Metadata()
        if "[" in value:
            if not value.endswith("]"):
                raise ParsingError(
                    self.nb_line,
                    "metadata block must end with ']'"
                )
            before, metadata = value.split("[", 1)
            metadata = metadata[:-1]
            metadata_cls = self._parse_metadata(metadata)
        elif "]" in value:
            raise ParsingError(
                self.nb_line,
                "found ']' without matching '['"
            )
        else:
            before = value
        fields = before.split()
        if len(fields) != 3:
            raise ParsingError(
                self.nb_line,
                f"hub needs exactly 3 fields (name x y), got {len(fields)}"
            )
        name, x, y = fields
        try:
            result = Hub(name=name, x=x, y=y, role=key, metadata=metadata_cls)
        except ValidationError as e:
            raise ParsingError(
                self.nb_line,
                f"Error in the hub creation: {e}"
            )
        if name in self.area_seen:
            raise ParsingError(
                self.nb_line,
                f"No duplicates, this hub already exists: {name}"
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
        if self.nb_start > 1:
            raise ParsingError(
                self.nb_line,
                "end_hub defined twice"
            )
        self.hubs.append(result)
        self.area_seen[name] = result

    def _parse_connection(self, value: str) -> None:
        max_link_capacity = 1
        value = value.strip()
        if "[" in value:
            if not value.endswith("]"):
                raise ParsingError(
                    self.nb_line,
                    "metadata block must end with ']'"
                )
            before, metadata = value.split("[", 1)
            metadata = metadata[:-1]
            seen_capacity = False
            for item in metadata.split():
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
                except ValueError:
                    raise ParsingError(
                        self.nb_line,
                        f"max_link_capacity must be an integer: "
                        f"'{raw_capacity}'"
                    )
                seen_capacity = True

        elif "]" in value:
            raise ParsingError(
                self.nb_line,
                "found ']' without matching '['"
            )

        else:
            before = value
        if not before.strip():
            raise ParsingError(
                self.nb_line,
                "missing zones after 'connection:'"
            )
        fields = before.strip().split('-')
        if len(fields) != 2:
            raise ParsingError(
                self.nb_line,
                f"connection needs exactly 2 zones (zone-zone2), got {len(fields)}"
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
                f"Unable to connect a hub to itself"
            )
        a, b = sorted([left_hub, right_hub])
        if (a, b) in self.links_seen:
            raise ParsingError(
                self.nb_line,
                f"This connection already exists: {left_hub}-{right_hub}"
            )
        try:
            result = Connection(left_hub=left_hub, right_hub=right_hub, max_link_capacity=max_link_capacity)
        except ValidationError as e:
            raise ParsingError(
                self.nb_line,
                f"Error in the connection creation: {e}"
            )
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

    def load_data(self) -> int:  # TODO -> Map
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
            if self.nb_start == 0 or self.nb_end == 0:
                raise ParsingError(
                    self.nb_line,
                    "Missing start_hub and/or end_hub")

            return self.nb_drones
            # TODO result = Map(nb_drones=..., hubs=..., connections=...)
            # TODO return result

        except FileNotFoundError:
            raise FileError(f"File '{self.file_path}' not found")

        except PermissionError:
            raise FileError(
                f"Not authorized to read '{self.file_path}'"
            )

        except UnicodeDecodeError:
            raise FileError(
                f"File '{self.file_path}' is not in UTF-8"
            )

        except OSError as e:
            raise FileError(
                f"OS Error: {e}"
            )


if __name__ == "__main__":
    try:
        print(Parser("mapexample.txt").load_data())
    except (ParsingError, FileError) as e:
        print(f"Error: {e}")
        sys.exit(1)

# Nettoyage

# Ignorer les lignes vides et les commentaires #.
# Supprimer les commentaires de fin de ligne ? Le sujet dit « comments start with # and are ignored ». Décide si hub: a 0 0 # note est valide, et teste-le.

# Structure

# La première ligne significative doit être nb_drones:. Les lignes de commentaires avant ne comptent pas, mais une zone avant nb_drones est une erreur.
# Reconnaître le préfixe (start_hub:, end_hub:, hub:, connection:). Préfixe inconnu → erreur avec la ligne.
# nb_drones apparaissant deux fois → à toi de décider (erreur, probablement).

# Conversion et erreurs

# Dé# couper chaque ligne, convertir les types, construire les modèles.
# Garder le numéro de ligne partout (enumerate(..., start=1)).
# Attraper ValidationError et ValueError, et les re-lever en ParsingError(ligne, cause).

# Co# ntrôles qui ne peuvent vivre que dans le parseur (ceux qu’on a identifiés)

# Connexion vers une zone pas encore définie à cette ligne.
# Deuxième start_hub ou end_hub, avec la bonne ligne.
# Mé# tadonnées : crochet non fermé, clé= sans valeur, clé inconnue, clé en double.
