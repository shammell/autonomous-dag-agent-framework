"""ANSI escape code CLI formatter (zero-dependency)."""
import sys
import os


class ANSIColor:
    """ANSI color codes (Windows 10+ compatible)."""
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"

    # Colors
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"


class CLIFormatter:
    """Professional terminal output formatter."""

    # ASCII-safe status indicators (Unicode falls back on Windows)
    PENDING = "[⏳]" if sys.platform != "win32" else "[...]"
    RUNNING = "[⚙️]" if sys.platform != "win32" else "[*]"
    SUCCESS = "[✅]" if sys.platform != "win32" else "[+]"
    FAILED = "[❌]" if sys.platform != "win32" else "[-]"

    def __init__(self, use_color: bool = True):
        self.use_color = use_color and self._supports_ansi()

    @staticmethod
    def _supports_ansi() -> bool:
        """Check if terminal supports ANSI codes."""
        if sys.platform == "win32":
            # Windows 10+ supports ANSI
            return True
        return True

    def _colorize(self, text: str, color: str) -> str:
        """Apply color if supported."""
        if not self.use_color:
            return text
        return f"{color}{text}{ANSIColor.RESET}"

    def input_prompt(self, label: str, color: str = None) -> str:
        """Colored input prompt (for interactive mode)."""
        if color is None:
            color = ANSIColor.CYAN
        prompt_text = self._colorize(label, color)
        return input(prompt_text)

    def header(self, title: str) -> str:
        """Format section header."""
        line = "=" * 70
        header_line = self._colorize(line, ANSIColor.CYAN)
        title_line = self._colorize(f"  {title}", ANSIColor.BOLD + ANSIColor.CYAN)
        return f"\n{header_line}\n{title_line}\n{header_line}\n"

    def planning_phase(self, goal: str, num_tasks: int) -> str:
        """Format DAG planning phase."""
        header = self._colorize("[PLANNING MANAGER]", ANSIColor.CYAN + ANSIColor.BOLD)
        goal_text = self._colorize(f"Goal: {goal}", ANSIColor.BLUE)
        tasks_text = self._colorize(f"Tasks: {num_tasks}", ANSIColor.BLUE)
        return f"\n{header}\n  {goal_text}\n  {tasks_text}\n"

    def dag_validated(self, execution_order: list) -> str:
        """Format DAG validation success."""
        status = self._colorize("[OK] DAG VALIDATED", ANSIColor.GREEN + ANSIColor.BOLD)
        order_text = self._colorize(f"Execution order: {len(execution_order)} tasks", ANSIColor.GREEN)
        return f"{status}\n  {order_text}\n"

    def dag_invalid(self, errors: list) -> str:
        """Format DAG validation failure."""
        status = self._colorize("[FAIL] DAG INVALID", ANSIColor.RED + ANSIColor.BOLD)
        error_text = self._colorize(f"Errors: {errors}", ANSIColor.RED)
        return f"{status}\n  {error_text}\n"

    def task_start(self, task_num: int, total_tasks: int, description: str) -> str:
        """Format task execution start."""
        running = self._colorize(self.RUNNING, ANSIColor.YELLOW)
        header = self._colorize(f"[TASK {task_num}/{total_tasks}]", ANSIColor.YELLOW + ANSIColor.BOLD)
        desc = self._colorize(description, ANSIColor.YELLOW)
        return f"\n{running} {header}\n   {desc}\n"

    def thinking(self, thought: str) -> str:
        """Format LLM thinking phase."""
        label = self._colorize("[THINKING]", ANSIColor.YELLOW)
        thought_text = self._colorize(thought[:80], ANSIColor.DIM + ANSIColor.YELLOW)
        return f"   {label} {thought_text}...\n"

    def tool_call(self, tool_name: str, input_data: dict) -> str:
        """Format tool call."""
        label = self._colorize("[TOOL CALL]", ANSIColor.MAGENTA)
        tool = self._colorize(tool_name, ANSIColor.MAGENTA + ANSIColor.BOLD)
        return f"   {label} → {tool}\n"

    def observation(self, output: str) -> str:
        """Format tool observation."""
        label = self._colorize("[OBSERVATION]", ANSIColor.BLUE)
        obs_text = self._colorize(output[:60], ANSIColor.DIM + ANSIColor.BLUE)
        return f"   {label} {obs_text}...\n"

    def task_completed(self, answer: str, latency_ms: float, memory_mb: float) -> str:
        """Format task completion."""
        status = self._colorize(self.SUCCESS, ANSIColor.GREEN)
        answer_text = self._colorize(answer[:70], ANSIColor.GREEN)
        telemetry = self._colorize(
            f"[TIME] {latency_ms:.1f}ms | [MEM] {memory_mb:.1f}MB",
            ANSIColor.DIM + ANSIColor.GREEN
        )
        return f"{status} {answer_text}\n   {telemetry}\n"

    def task_failed(self, error: str, latency_ms: float, memory_mb: float) -> str:
        """Format task failure."""
        status = self._colorize(self.FAILED, ANSIColor.RED)
        error_text = self._colorize(error[:70], ANSIColor.RED)
        telemetry = self._colorize(
            f"[TIME] {latency_ms:.1f}ms | [MEM] {memory_mb:.1f}MB",
            ANSIColor.DIM + ANSIColor.RED
        )
        return f"{status} {error_text}\n   {telemetry}\n"

    def execution_summary(self, completed: int, failed: int, total_time_s: float, log_path: str) -> str:
        """Format execution summary."""
        header = self._colorize("=" * 70, ANSIColor.CYAN)
        summary_line = self._colorize(
            f"SUMMARY: {completed} completed, {failed} failed",
            ANSIColor.BOLD + (ANSIColor.GREEN if failed == 0 else ANSIColor.YELLOW)
        )
        time_line = self._colorize(f"Total time: {total_time_s:.2f}s", ANSIColor.DIM + ANSIColor.CYAN)
        log_line = self._colorize(f"Audit log: {log_path}", ANSIColor.BLUE)
        return f"\n{header}\n{summary_line}\n{time_line}\n{log_line}\n{header}\n"
