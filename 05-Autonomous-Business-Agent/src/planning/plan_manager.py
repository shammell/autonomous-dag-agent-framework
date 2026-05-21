from typing import List, Set, Dict, Optional
from collections import defaultdict, deque
from uuid import UUID
from ..models.task import Task, DAGPlan


class PlanManager:
    """Zero-dependency DAG planner with topological sort."""

    def __init__(self):
        self._adjacency: Dict[UUID, Set[UUID]] = defaultdict(set)
        self._reverse_adjacency: Dict[UUID, Set[UUID]] = defaultdict(set)

    def build_plan(self, goal: str, tasks: List[Task]) -> DAGPlan:
        """Construct DAG and validate."""
        plan = DAGPlan(goal=goal, tasks=tasks)

        # Build adjacency lists
        self._adjacency.clear()
        self._reverse_adjacency.clear()
        task_map = {t.task_id: t for t in tasks}

        for task in tasks:
            for dep_id in task.dependencies:
                if dep_id not in task_map:
                    plan.validation_errors.append(
                        f"Task {task.task_id} depends on non-existent task {dep_id}"
                    )
                    return plan
                self._adjacency[dep_id].add(task.task_id)
                self._reverse_adjacency[task.task_id].add(dep_id)

        # Detect cycles
        cycles = self._find_cycles(task_map)
        if cycles:
            plan.validation_errors.append(f"Circular dependencies detected: {cycles}")
            return plan

        # Topological sort (Kahn's algorithm)
        execution_order = self._topological_sort(task_map)
        if execution_order is None:
            plan.validation_errors.append("Failed to compute execution order (graph has cycles)")
            return plan

        plan.execution_order = execution_order
        plan.is_valid = True
        return plan

    def _topological_sort(self, task_map: Dict[UUID, Task]) -> Optional[List[UUID]]:
        """Kahn's algorithm for topological ordering."""
        in_degree = defaultdict(int)

        for task_id in task_map:
            in_degree[task_id] = len(self._reverse_adjacency[task_id])

        queue = deque([tid for tid, deg in in_degree.items() if deg == 0])
        result = []

        while queue:
            current = queue.popleft()
            result.append(current)

            for neighbor in self._adjacency[current]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        if len(result) == len(task_map):
            return result
        return None

    def _find_cycles(self, task_map: Dict[UUID, Task]) -> List[List[UUID]]:
        """DFS-based cycle detection with path tracking."""
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {tid: WHITE for tid in task_map}
        cycles = []
        path = []

        def dfs(node: UUID):
            color[node] = GRAY
            path.append(node)

            for neighbor in self._adjacency.get(node, set()):
                if color[neighbor] == GRAY:
                    cycle_start = path.index(neighbor)
                    cycle = path[cycle_start:] + [neighbor]
                    cycles.append(cycle)
                elif color[neighbor] == WHITE:
                    dfs(neighbor)

            path.pop()
            color[node] = BLACK

        for task_id in task_map:
            if color[task_id] == WHITE:
                dfs(task_id)

        # Deduplicate
        unique_cycles = []
        seen = set()
        for cycle in cycles:
            key = frozenset(cycle)
            if key not in seen:
                seen.add(key)
                unique_cycles.append(cycle)

        return unique_cycles
