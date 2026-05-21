import argparse
import asyncio
import os
import sys
import time
from pathlib import Path
from uuid import UUID

# Enable ANSI escape sequences on Windows 10+ (Virtual Terminal Processing)
if sys.platform == "win32":
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE = -11
        mode = ctypes.c_long()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            # Enable Virtual Terminal Processing flag (0x0004)
            mode.value |= 0x0004
            kernel32.SetConsoleMode(handle, mode)
    except Exception:
        # Fallback: Try colorama for older Windows
        try:
            from colorama import init
            init(autoreset=True)
        except ImportError:
            pass

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.planning.plan_manager import PlanManager
from src.execution.react_executor import ReActExecutor
from src.execution.context_manager import ContextManager
from src.llm.groq_client import GroqClient
from src.telemetry.execution_auditor import ExecutionAuditor
from src.tools.market_search import MarketSearchTool
from src.tools.financial_analyzer import FinancialAnalyzer
from src.models.task import Task
from src.utils.cli_formatter import CLIFormatter


def get_interactive_tasks(cli: CLIFormatter) -> tuple[str, list[Task]]:
    """Prompt user interactively for goal and tasks."""
    print(cli.header("INTERACTIVE MODE"))

    # Get main goal
    goal = input(cli._colorize("Enter the Main Business Goal: ", "\033[36m")).strip()
    if not goal:
        goal = "General business analysis"

    tasks = []
    task_descriptions = {}

    while True:
        task_num = len(tasks) + 1
        desc = input(cli._colorize(f"Enter Task Description #{task_num} (or type 'done' to finish): ", "\033[33m")).strip()

        if desc.lower() == "done":
            if not tasks:
                print(cli._colorize("At least one task is required.", "\033[31m"))
                continue
            break

        if not desc:
            continue  # Skip empty lines silently

        # Create task with empty dependencies for now
        task = Task(description=desc, dependencies=[])
        tasks.append(task)
        task_descriptions[task_num] = task.task_id

        # Ask for dependencies
        if task_num > 1:
            dep_input = input(
                cli._colorize(
                    f"Enter comma-separated task numbers this task depends on "
                    f"(e.g., '1,2' or leave empty): ",
                    "\033[34m"
                )
            ).strip()

            if dep_input:
                try:
                    dep_indices = [int(x.strip()) for x in dep_input.split(",") if x.strip()]
                    for dep_idx in dep_indices:
                        if 1 <= dep_idx < task_num:
                            task.dependencies.append(task_descriptions[dep_idx])
                except ValueError:
                    pass  # Silently skip invalid input

    return goal, tasks


async def main(interactive: bool = False):
    """Main execution pipeline with professional CLI."""
    cli = CLIFormatter(use_color=True)
    start_time = time.time()

    # 1. Initialize components
    api_key = os.getenv("GROQ_API_KEY", "mock-key")
    mock_mode = os.getenv("MOCK_MODE", "true").lower() == "true"
    use_real_search = os.getenv("USE_REAL_SEARCH", "false").lower() == "true"

    groq = GroqClient(api_key, mock_mode=mock_mode)

    tools = {
        "MarketSearchTool": MarketSearchTool(use_real_search=use_real_search),
        "FinancialAnalyzer": FinancialAnalyzer(),
    }

    auditor = ExecutionAuditor()
    context_mgr = ContextManager()

    executor = ReActExecutor(groq, tools, auditor, context_mgr)
    planner = PlanManager()

    # Print header
    print(cli.header("AUTONOMOUS BUSINESS AGENT"))

    # 2. Define goal and tasks (interactive or default)
    if interactive:
        goal, tasks = get_interactive_tasks(cli)
        print(cli._colorize(f"\n[OK] Loaded {len(tasks)} task(s) interactively.\n", "\033[32m"))
    else:
        # Default automated tasks (for evaluator/testing)
        goal = "Analyze market opportunities for AI startups"
        tasks = [
            Task(description="Search for AI startup market trends and growth rates"),
            Task(description="Analyze financial projections for AI SaaS companies"),
            Task(description="Compare competitor pricing models in AI space"),
        ]
        print(cli._colorize(f"[OK] Loaded {len(tasks)} default task(s).\n", "\033[32m"))

    # Print planning phase
    print(cli.planning_phase(goal, len(tasks)))

    # 3. Build DAG plan
    plan = planner.build_plan(goal, tasks)
    if not plan.is_valid:
        print(cli.dag_invalid(plan.validation_errors))
        return

    print(cli.dag_validated(plan.execution_order))

    # 4. Execute tasks in topological order
    completed_count = 0
    failed_count = 0
    task_start_times = {}

    for idx, task_id in enumerate(plan.execution_order, 1):
        task = next(t for t in plan.tasks if t.task_id == task_id)
        task_start_times[task_id] = time.time()

        print(cli.task_start(idx, len(plan.execution_order), task.description))

        # Execute with execution tracking
        task = await executor.execute_task(task)
        task_elapsed = (time.time() - task_start_times[task_id]) * 1000

        # Get memory from last log entry
        try:
            with open(auditor.log_path, "r") as f:
                last_line = f.readlines()[-1] if f.readlines() else "{}"
            import json
            last_log = json.loads(last_line)
            memory_mb = last_log.get("memory_rss_mb", 0)
        except Exception:
            memory_mb = 0

        if task.status == "COMPLETED":
            completed_count += 1
            answer = task.result.get("answer", "No answer") if task.result else ""
            print(cli.task_completed(answer, task_elapsed, memory_mb))
        else:
            failed_count += 1
            print(cli.task_failed(task.error_message, task_elapsed, memory_mb))

    # Print summary
    total_time = time.time() - start_time
    print(cli.execution_summary(completed_count, failed_count, total_time, str(auditor.log_path)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Autonomous Business Agent - Production-grade DAG task executor with ReAct LLM integration",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Automated mode (default - for evaluators/CI)
  python src/main.py

  # Interactive mode (dynamic prompts)
  python src/main.py --interactive
  python src/main.py -i
        """
    )

    parser.add_argument(
        "-i", "--interactive",
        action="store_true",
        help="Enable interactive mode: prompt for goal and tasks dynamically"
    )

    args = parser.parse_args()
    asyncio.run(main(interactive=args.interactive))
