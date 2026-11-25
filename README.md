### Parsing:

#### Parse connection
Protections against:
- connections with hub that doesn't exists
- connections with same hub (h1==h2)
- doublons connections
- connections inverses

Double parsing? Pydantic et maison. Ainsi, je peux créer facilement des objets avec Pydantic et comme ça on peut juste reutiliser la classe pydantic si quelqu'un veut recuperer le projet à partir d'une classe TODO vérifier ca

- deux zones ne peuvent pas partager les mêmes coordonnées (règle ajoutée, non imposée par le sujet
- type de zone ignoré ainsi que max drones sur le start et end: valeur ignorée donc non validée


Graphe:
- tout le monde dans hubs (affichage), mais seulement les non-bloquées dans les voisins
- capacité de start et end passée à nb_drones pour eviter les problemes

Usage:
- `make run`: lancement du menu avec les cartes du dossier maps.
- `make run ARGS="--terminal"`: lancement du menu avec l'affichage des résultats dans le terminal.
- `make run ARGS="maps/easy/01_linear_path.txt --terminal"`: lancement d'une carte avec l'affichage du résultat dans le terminal.
La structure attendue est un dossier maps contenant 4 sous-dossiers, avec 3 maps.
Mais le systeme est dynamique, puisqu'il va créer autant de catégories qu'il n'a de sous-dossiers
S'il y a des fichiers du dossier maps, qui sont hors sous-dossiers, alors ils vont dans la catégorie "autres"


Affichage en terminal:
- conditionné à l'aide du flag `--terminal`.

Construction de map:
- si une couleur inconnue est fournie, elle est simplement ignorée pour l'affichage et prendra la couleur par défaut. Les couleurs gérées sont: green, blue, red, yellow, black, magenta, cyan, white, purple, brown, orange, gold, maroon, violet, crimson, dark_red, dark_green, dark_blue, pink, gray


Visualisation:
1. Options: (gérées dans visu, pygame.K_r pour la touche r, pygame.K_RIGHT pour la fleche droite et liées à un event)
- space: play/pause
- left/right: step back/up
- up/down: slow down/sleep up
- r: restart
- ESC: back/quit
2. Notes
- Les zones spéciales ont leur contour coloré: restricted-orange, priority-rose, blocked-cross


Steps:
1. parsing, objet Map
2. Graph a partir de Map, méthodes pour recup voisins,...
3. Vérifier la solvabilité du graph, si minimum un chemin existe bien (bfs)


A README.md file must be provided at the root of your Git repository. Its purpose is
to allow anyone unfamiliar with the project (peers, staff, recruiters, etc.) to quickly
understand what the project is about, how to run it, and where to find more information
on the topic.
The README.md must include at least:
• The very first line must be italicized and read: This project has been created as part
of the 42 curriculum by <login1>[, <login2>[, <login3>[...]]].
• A “Description” section that clearly presents the project, including its goal and a
brief overview.
• An “Instructions” section containing any relevant information about compilation,
installation, and/or execution.
• A “Resources” section listing classic references related to the topic (documen-
tation, articles, tutorials, etc.), as well as a description of how AI was used —
specifying for which tasks and which parts of the project.
➠ Additional sections may be required depending on the project (e.g., usage
examples, feature list, technical choices, etc.).
Any required additions will be explicitly listed below.
• A detailed description of your algorithm choices and implementation strategy must
also be included.
• Documentation of the visual representation features and how they enhance the user
experience.
• Example input and expected output demonstrating the program’s functionality.
Your README must be written in English.
