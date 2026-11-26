*This project has been created as part of the 42 curriculum by autavern*
# FLY-IN

## Description
Section that clearly presents the project, including its goal and a
brief overview.
The goal of the fly-in project is simple: to manage some drones to find the cheapest way in terms of laps to bring all of them from the start to the end.
The drones move from hub to hub, thanks to connections placed between hubs.
Some hubs are specials:
- blocked: no drones can't go on or on the connections linked
- priority: if a drone has the choice between two hubs, he had to find the priority one.
- restricted:
- normal:

## Instructions
Section containing any relevant information about compilation,
installation, and/or execution.
## Example input

## Example output

## Algorithmic
A detailed description of your algorithm choices and implementation strategy must
also be included.
## Visual Representation
Documentation of the visual representation features and how they enhance the user
experience.
## Resources
### TODO titre
### AI Usage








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
- `make run ARGS="maps/easy/01_linear_path.txt"`: lancement d'une carte.
La structure attendue est un dossier maps contenant 4 sous-dossiers, avec 3 maps.
Mais le systeme est dynamique, puisqu'il va créer autant de catégories qu'il n'a de sous-dossiers
S'il y a des fichiers du dossier maps, qui sont hors sous-dossiers, alors ils vont dans la catégorie "autres"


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
