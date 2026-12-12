"""Time-expanded A* planner for all the drones."""

import heapq
from exception import PlannerError
from network import Network
from schedule import Reservations
from step import Step

SCALE = 1000


class Planner:
    """Plan every drone one after the other (time-expanded A*)."""

    def __init__(self, net: Network) -> None:
        """Prepare the heuristic and the search horizon.

        Args:
            net: Network on which drones are planned.
        """
        self.net = net
        self.dist = self._distance_to_end()
        self.horizon = 3 * (len(net.zones) + net.nb_drones) + 20

    def _distance_to_end(self) -> dict[str, int]:
        """Run Dijkstra from the end zone.

        Ignores capacities, so it never over-estimates (good A* heuristic).

        Returns:
            A dict {zone name: minimal turns to reach the end}.
        """
        dist: dict[str, int] = {self.net.end: 0}
        heap: list[tuple[int, str]] = [(0, self.net.end)]
        while heap:
            d, name = heapq.heappop(heap)
            if d > dist.get(name, d):
                continue
            cost = self.net.get_zone(name).move_cost
            for prev in self.net.neighbors(name):
                nd = d + cost
                if nd < dist.get(prev, nd + 1):
                    dist[prev] = nd
                    heapq.heappush(heap, (nd, prev))
        return dist

    def search(self, res: Reservations) -> list[Step]:
        """Find the best path for ONE drone given the existing bookings.

        Args:
            res: Reservations already made by the previous drones.

        Returns:
            The steps of the drone from start to end.

        Raises:
            PlannerError: If no path exists within the horizon.
        """
        net = self.net
        if net.start not in self.dist:
            raise PlannerError("No path between start and end.")

        start_state = (net.start, 0)
        heap: list[tuple[int, int, str, int]] = [
            (self.dist[net.start] * SCALE, 0, net.start, 0)
        ]
        parent: dict[tuple[str, int], tuple[tuple[str, int], list[Step]]] = {}
        best_g: dict[tuple[str, int], int] = {start_state: 0}
        closed: set[tuple[str, int]] = set()

        while heap:
            _, g, name, turn = heapq.heappop(heap)
            state = (name, turn)
            if state in closed:
                continue
            closed.add(state)

            if name == net.end:
                return self._rebuild(parent, state)
            if turn >= self.horizon:
                continue

            zone = net.get_zone(name)
            if res.zone_free(zone, turn + 1):
                self._push(heap, best_g, parent, state, (name, turn + 1),
                           g + SCALE, [])

            for nxt in net.neighbors(name):
                if nxt not in self.dist:
                    continue
                target = net.get_zone(nxt)
                link = net.get_link(name, nxt)
                cost = target.move_cost
                arrive = turn + cost

                if not all(res.link_free(link, t)
                           for t in range(turn + 1, arrive + 1)):
                    continue
                if not res.zone_free(target, arrive):
                    continue

                steps = [Step(t, name, nxt, t < arrive)
                         for t in range(turn + 1, arrive + 1)]
                penalty = 0 if target.kind == "priority" else 1
                self._push(heap, best_g, parent, state, (nxt, arrive),
                           g + cost * SCALE + penalty, steps)

        raise PlannerError(f"No path found within {self.horizon} turns.")

    def _push(
        self,
        heap: list[tuple[int, int, str, int]],
        best_g: dict[tuple[str, int], int],
        parent: dict[tuple[str, int], tuple[tuple[str, int], list[Step]]],
        came_from: tuple[str, int],
        state: tuple[str, int],
        g: int,
        steps: list[Step],
    ) -> None:
        """Push a state in the open list if it improves the best cost.

        Args:
            heap: Open list of the A* search.
            best_g: Best known cost for each state.
            parent: Predecessor of each state, with the steps taken.
            came_from: State the move starts from.
            state: New state (zone name, turn).
            g: Cost to reach the new state.
            steps: Steps performed to reach the new state.
        """
        if g >= best_g.get(state, g + 1):
            return
        best_g[state] = g
        parent[state] = (came_from, steps)
        f = g + self.dist[state[0]] * SCALE
        heapq.heappush(heap, (f, g, state[0], state[1]))

    @staticmethod
    def _rebuild(
        parent: dict[tuple[str, int], tuple[tuple[str, int], list[Step]]],
        state: tuple[str, int],
    ) -> list[Step]:
        """Rebuild the full path by following the parents backwards.

        Args:
            parent: Predecessor of each state, with the steps taken.
            state: Final state (end zone).

        Returns:
            The steps from the start to the final state.
        """
        path: list[Step] = []
        while state in parent:
            state, steps = parent[state]
            path = steps + path
        return path

    def plan_all(self) -> list[list[Step]]:
        """Plan all the drones, one after the other.

        Returns:
            plans[i] is the list of Step of drone i.

        Raises:
            PlannerError: If a drone cannot reach the end.
        """
        reservations = Reservations()
        plans: list[list[Step]] = []
        for _ in range(self.net.nb_drones):
            path = self.search(reservations)
            reservations.book(path)
            plans.append(path)
        return plans
