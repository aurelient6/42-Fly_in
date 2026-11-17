### Parsing:

#### Parse connection
Protections against:
- connections with hub that doesn't exists
- connections with same hub (h1==h2)
- doublons connections
- connections inverses


- deux zones ne peuvent pas partager les mêmes coordonnées (règle ajoutée, non imposée par le sujet
- type de zone ignoré ainsi que max drones sur le start et end: valeur ignorée donc non validée



Graphe:
- tout le monde dans hubs (affichage), mais seulement les non-bloquées dans les voisins
- capacité de start et end passée à nb_drones pour eviter les problemes


Steps:
1. parsing, objet Map
2. Graph a partir de Map, méthodes pour recup voisins,...
3. Vérifier la solvabilité du graph, si minimum un chemin existe bien (bfs)
