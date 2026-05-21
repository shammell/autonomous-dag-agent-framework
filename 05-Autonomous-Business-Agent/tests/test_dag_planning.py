import pytest
from uuid import UUID
from src.models.task import Task, DAGPlan
from src.planning.plan_manager import PlanManager


@pytest.fixture
def planner():
    return PlanManager()


def test_linear_dependencies(planner):
    """A -> B -> C"""
    a = Task(description="Task A")
    b = Task(description="Task B", dependencies=[a.task_id])
    c = Task(description="Task C", dependencies=[b.task_id])

    plan = planner.build_plan("Test linear", [a, b, c])
    assert plan.is_valid
    assert plan.execution_order == [a.task_id, b.task_id, c.task_id]


def test_parallel_tasks(planner):
    """A, B, C independent"""
    a = Task(description="Task A")
    b = Task(description="Task B")
    c = Task(description="Task C")

    plan = planner.build_plan("Test parallel", [a, b, c])
    assert plan.is_valid
    assert len(plan.execution_order) == 3
    assert set(plan.execution_order) == {a.task_id, b.task_id, c.task_id}


def test_diamond_dag(planner):
    """A -> B -> D, A -> C -> D"""
    a = Task(description="Task A")
    b = Task(description="Task B", dependencies=[a.task_id])
    c = Task(description="Task C", dependencies=[a.task_id])
    d = Task(description="Task D", dependencies=[b.task_id, c.task_id])

    plan = planner.build_plan("Test diamond", [a, b, c, d])
    assert plan.is_valid
    order = plan.execution_order
    assert order[0] == a.task_id
    assert order[-1] == d.task_id
    assert order.index(b.task_id) < order.index(d.task_id)
    assert order.index(c.task_id) < order.index(d.task_id)


def test_circular_dependency(planner):
    """A -> B -> C -> A"""
    a = Task(description="Task A")
    b = Task(description="Task B", dependencies=[a.task_id])
    c = Task(description="Task C", dependencies=[b.task_id, a.task_id])
    a.dependencies = [c.task_id]

    plan = planner.build_plan("Test cycle", [a, b, c])
    assert not plan.is_valid
    assert any("Circular" in e for e in plan.validation_errors)


def test_missing_dependency(planner):
    """Task depends on non-existent UUID"""
    from uuid import uuid4
    a = Task(description="Task A", dependencies=[uuid4()])

    plan = planner.build_plan("Test missing", [a])
    assert not plan.is_valid
    assert any("non-existent" in e for e in plan.validation_errors)


def test_self_loop(planner):
    """Task depends on itself"""
    a = Task(description="Task A")
    a.dependencies = [a.task_id]

    plan = planner.build_plan("Test self-loop", [a])
    assert not plan.is_valid
    assert any("Circular" in e for e in plan.validation_errors)


def test_large_dag(planner):
    """Performance test: 100 linear tasks"""
    import time
    tasks = [Task(description=f"Task {i}") for i in range(100)]
    for i in range(1, 100):
        tasks[i].dependencies = [tasks[i - 1].task_id]

    start = time.time()
    plan = planner.build_plan("Test large", tasks)
    elapsed = (time.time() - start) * 1000

    assert plan.is_valid
    assert len(plan.execution_order) == 100
    assert elapsed < 100  # < 100ms


def test_empty_task_list(planner):
    """Empty task list"""
    plan = planner.build_plan("Test empty", [])
    assert plan.is_valid
    assert plan.execution_order == []
