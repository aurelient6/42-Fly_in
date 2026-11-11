import sys
# TODO from models import Map, Connection, Hub
from parsing_error import ParsingError
from file_error import FileError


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
        self.nb_start: int = 0
        self.nb_end: int = 0
        self.nb_line: int = 0

    def load_data(self) -> int:  # TODO -> Map
        """Read the file and parse its content."""
        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                for line in f:
                    self.nb_line += 1
                    clean_line = line.split("#", 1)[0]
                    if not clean_line.strip():
                        continue
                    if self.nb_drones is None:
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
                        except ValueError as e:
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
                    else:
                        # TODO hubs et connections
                        continue
            if self.nb_drones is None:
                raise ParsingError(0, "missing nb_drones")

            return self.nb_drones
            # TODO result = Map(nb_drones=..., hubs=..., connections=...)
            # TODO return result

        except FileNotFoundError as e:
            raise FileError(f"File '{self.file_path}' not found")

        except PermissionError as e:
            raise FileError(
                f"Not authorized to read '{self.file_path}'"
            )

        except UnicodeDecodeError as e:
            raise FileError(
                f"File '{self.file_path}' is not in UTF-8"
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
