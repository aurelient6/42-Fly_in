from graph import Graph
from unsolvable_error import UnsolvableMapError
from collections import deque

class FeasibilityChecker:
    def __init__(self, graph_data: Graph) -> None:
        self.graph = graph_data

    def _check_start_connected(self) -> None:
        if not self.graph.neighbors(self.graph.start_hub):
            raise UnsolvableMapError("Start hub not connected with other hub")

    def _check_end_connected(self) -> None:
        if not self.graph.neighbors(self.graph.end_hub):
            raise UnsolvableMapError("End hub not connected with other hub")

    def _check_path_exists(self) -> None:
        path = deque(self.graph.start_hub)
        area_seen = set()
        end_reachable = False
        for ... :
            if name == self.graph.end_hub:
                end_reachable = True
                break

        if end_reachable

        # boucle : retirer un nom à gauche, s’il vaut le nom de l’end, c’est fini ; sinon ajouter ses voisins non visités (et les marquer visités à l’ajout) ;
        # file vide sans avoir trouvé l’end : lever UnsolvableMapError("no path between start_hub and end_hub").

    def check(self) -> None:
        self._check_start_connected()
        self._check_end_connected()
        self._check_path_exists()
