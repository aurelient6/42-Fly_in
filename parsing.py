import sys
# #TODO from models import Map
from parsing_error import ParsingError
from file_error import FileError


def load_data(file_name: str) -> int:  # TODO -> Map
    nb_drones: int | None = None
    nb_line = 0
    try:
        with open(file_name, "r", encoding="utf-8") as f:
            for line in f:
                nb_line += 1
                clean_line = line.split("#", 1)[0]
                if not clean_line.strip():
                    continue
                if nb_drones is None:
                    if ":" not in clean_line:
                        raise ParsingError(
                            nb_line,
                            "missing ':' after nb_drones"
                        )
                    key, raw_value = clean_line.split(":", 1)
                    if key.strip() != "nb_drones":
                        raise ParsingError(
                            nb_line,
                            "The first line should be: nb_drones: <x>"
                        )
                    if not raw_value.strip():
                        raise ParsingError(
                            nb_line,
                            "missing value for nb_drones"
                        )
                    try:
                        nb_drones = int(raw_value.strip())
                    except ValueError:
                        raise ParsingError(
                            nb_line,
                            f"nb_drones must be an integer:"
                            f" '{raw_value.strip()}'"
                        )
                    if nb_drones <= 0:
                        raise ParsingError(
                            nb_line,
                            "nb_drones must be positive"
                        )
                else:
                    # TODO hubs et connections
                    continue
        if nb_drones is None:
            raise ParsingError(0, "missing nb_drones")

        return nb_drones
    #   TODO result = Map(nb_drones=nb_drones, hubs=hubs, connections=connections)
    #   TODO return result

    except FileNotFoundError:
        raise FileError(f"File '{file_name}' not found")

    except PermissionError:
        raise FileError(f"Not authorized to read '{file_name}")

    except UnicodeDecodeError:
        raise FileError(f"File '{file_name}' is not in UTF-8")


if __name__ == "__main__":
    try:
        print(load_data("mapexazmple.txt"))
    except ParsingError as e:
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
