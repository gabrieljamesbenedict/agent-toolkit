from __future__ import annotations

import fnmatch
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent

AGENT_SPECS: dict[str, dict[str, Any]] = {
    "orchestrator": {
        "path": REPO_ROOT / "agents" / "orchestrator.md",
        "mode": "primary",
        "canonical_name": None,
    },
    "advisor": {
        "path": REPO_ROOT / "subagents" / "advisor.md",
        "mode": "subagent",
        "canonical_name": "Advisor",
    },
    "explorer": {
        "path": REPO_ROOT / "subagents" / "explorer.md",
        "mode": "subagent",
        "canonical_name": "Explorer",
    },
    "editor": {
        "path": REPO_ROOT / "subagents" / "editor.md",
        "mode": "subagent",
        "canonical_name": "Editor",
    },
    "git-manager": {
        "path": REPO_ROOT / "subagents" / "git-manager.md",
        "mode": "subagent",
        "canonical_name": "Git Manager",
    },
    "tester": {
        "path": REPO_ROOT / "subagents" / "tester.md",
        "mode": "subagent",
        "canonical_name": "Tester",
    },
}

SUBAGENT_IDS = ("advisor", "explorer", "editor", "git-manager", "tester")
SUBAGENT_CANONICAL_NAMES = ("Advisor", "Explorer", "Editor", "Git Manager", "Tester")

JSON_REPORT_FIELDS = (
    "agent",
    "task_id",
    "status",
    "next_action",
    "summary",
    "touched_files",
    "data",
    "errors",
)
STATUS_VALUES = ("ok", "partial", "error", "blocked")
NEXT_ACTION_VALUES = (
    "continue",
    "retry",
    "consult_advisor",
    "escalate_to_user",
    "ready_to_merge",
    "complete",
)
COMMIT_TYPES = ("feat", "fix", "refactor", "style", "docs", "build", "chore")
GIT_MODES = ("create_branch", "commit_and_push", "merge_and_cleanup")

TEMPLATE_PLACEHOLDERS: dict[str, tuple[str, ...]] = {
    "Advisor": (
        "{{task_id}}",
        "{{branch}}",
        "{{perspective_or_focus}}",
        "{{problem_summary}}",
        "{{context_and_findings}}",
        "{{decision_or_plan_needed}}",
    ),
    "Explorer": (
        "{{task_id}}",
        "{{branch}}",
        "{{target_concept_or_symbols}}",
        "{{search_scope}}",
    ),
    "Editor": (
        "{{task_id}}",
        "{{branch}}",
        "{{file_path}}",
        "{{operation}}",
        "{{short_edit_description}}",
        "{{lang}}",
        "{{old_string}}",
        "{{new_string}}",
    ),
    "Git Manager": (
        "{{task_id}}",
        "{{mode}}",
        "{{base_branch}}",
        "{{feature_branch}}",
        "{{touched_files_list}}",
        "{{change_summary}}",
    ),
    "Tester": (
        "{{task_id}}",
        "{{branch}}",
        "{{test_scope}}",
        "{{test_commands}}",
        "{{touched_files_list}}",
    ),
}

EXPECTED_READ_RULES = [
    ("*", "allow"),
    ("*.env", "deny"),
    ("*.env.*", "deny"),
    ("*.env.example", "allow"),
]


def parse_agent_markdown(path: Path) -> tuple[dict[str, Any], str]:
    text = path.read_text(encoding="utf-8")
    normalized = text.replace("\r\n", "\n")
    if not normalized.startswith("---\n"):
        raise AssertionError(f"{path} must start with YAML frontmatter '---'")
    end_idx = normalized.find("\n---\n", 4)
    if end_idx == -1:
        raise AssertionError(f"{path} is missing closing YAML frontmatter '---'")
    raw_yaml = normalized[4:end_idx]
    body = normalized[end_idx + 5 :]
    frontmatter = yaml.safe_load(raw_yaml)
    if not isinstance(frontmatter, dict):
        raise AssertionError(f"{path} frontmatter must parse to a YAML mapping")
    return frontmatter, body


def extract_four_backtick_blocks(markdown_body: str) -> list[tuple[str, str]]:
    """Return list of (info_string, inner_content) for all ```` fenced blocks."""
    lines = markdown_body.splitlines()
    blocks: list[tuple[str, str]] = []
    in_block = False
    info = ""
    buf: list[str] = []

    for line in lines:
        stripped = line.strip()
        if not in_block:
            if stripped.startswith("````"):
                in_block = True
                info = stripped[4:].strip()
                buf = []
        else:
            if stripped == "````":
                blocks.append((info, "\n".join(buf)))
                in_block = False
                info = ""
                buf = []
            else:
                buf.append(line)

    if in_block:
        raise AssertionError("Unclosed 4-backtick (````) fence block in markdown body")
    return blocks


def extract_json_code_blocks(markdown_body: str) -> list[str]:
    pattern = re.compile(r"(?m)^```json\s*\n(.*?)^```\s*$", re.DOTALL)
    return [m.group(1) for m in pattern.finditer(markdown_body)]


def evaluate_opencode_permissions(
    rules: list[dict[str, str]], action: str, resource: str = "*"
) -> str | None:
    """Evaluate OpenCode compiled permission rules using last-match-wins."""
    verdict: str | None = None
    for rule in rules:
        r_action = rule.get("action", "")
        r_resource = rule.get("resource", "*")
        if (r_action == "*" or r_action == action) and (
            r_resource == "*" or fnmatch.fnmatchcase(resource, r_resource)
        ):
            verdict = rule.get("effect")
    return verdict


def run_opencode_debug_agents(opencode_bin: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    if opencode_bin.lower().endswith(".ps1"):
        shell = shutil.which("pwsh") or shutil.which("powershell")
        if not shell:
            raise unittest.SkipTest("PowerShell not available to execute opencode.ps1")
        cmd = [shell, "-NoLogo", "-NoProfile", "-NonInteractive", "-File", opencode_bin, "debug", "agents"]
    else:
        cmd = [opencode_bin, "debug", "agents"]
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )


class TestFileLayout(unittest.TestCase):
    def test_required_agent_files_exist_and_non_empty(self) -> None:
        for agent_id, spec in AGENT_SPECS.items():
            path: Path = spec["path"]
            with self.subTest(agent=agent_id, path=path):
                self.assertTrue(path.is_file(), f"Missing agent definition: {path}")
                content = path.read_text(encoding="utf-8").strip()
                self.assertTrue(content, f"Agent definition is empty: {path}")

    def test_existing_repo_artifacts_preserved(self) -> None:
        preserved = [
            REPO_ROOT / "agents" / ".gitkeep",
            REPO_ROOT / "subagents" / ".gitkeep",
            REPO_ROOT / "skills" / ".gitkeep",
            REPO_ROOT / "skills" / "git-commit" / "SKILL.md",
            REPO_ROOT / "README.md",
            REPO_ROOT / "multi_agent_orchestration_system_specification.md",
            REPO_ROOT / ".gitignore",
        ]
        for path in preserved:
            with self.subTest(path=path):
                self.assertTrue(path.exists(), f"Expected existing artifact missing: {path}")

    def test_no_opencode_runtime_or_plugin_code_added(self) -> None:
        forbidden_dirs = {"plugins", ".opencode"}
        forbidden_exts = {".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs"}
        for path in REPO_ROOT.rglob("*"):
            rel = path.relative_to(REPO_ROOT)
            if ".git" in rel.parts or "__pycache__" in rel.parts:
                continue
            if path.is_dir() and path.name in forbidden_dirs:
                self.fail(f"Unexpected runtime/plugin directory found: {rel}")
            if path.is_file():
                self.assertNotIn(
                    path.suffix.lower(),
                    forbidden_exts,
                    f"Unexpected JS/TS runtime or plugin file found: {rel}",
                )
                self.assertNotEqual(
                    path.name,
                    "package.json",
                    f"Unexpected package.json found: {rel}",
                )
                if path.suffix.lower() == ".py":
                    self.assertEqual(
                        rel.parts[0],
                        "tests",
                        f"Python code must not exist outside tests/: {rel}",
                    )


class TestFrontmatterAndPermissions(unittest.TestCase):
    def test_frontmatter_metadata_and_model_policy(self) -> None:
        for agent_id, spec in AGENT_SPECS.items():
            with self.subTest(agent=agent_id):
                fm, _ = parse_agent_markdown(spec["path"])
                self.assertIsInstance(fm.get("description"), str)
                self.assertTrue(fm["description"].strip(), f"{agent_id}: description must be non-empty")
                self.assertEqual(fm.get("mode"), spec["mode"])
                if spec["mode"] == "subagent":
                    self.assertTrue(fm.get("hidden"), f"{agent_id}: subagent must set hidden: true")
                self.assertNotIn("model", fm, f"{agent_id}: model key must be strictly omitted")
                self.assertNotIn("tools", fm, f"{agent_id}: deprecated tools key must not be used")
                self.assertIn("permission", fm, f"{agent_id}: permission block is required")
                perm = fm["permission"]
                self.assertIsInstance(perm, dict)
                keys = list(perm.keys())
                self.assertTrue(keys, f"{agent_id}: permission must not be empty")
                self.assertEqual(keys[0], "*", f"{agent_id}: '*' must be the first key in permission")
                self.assertEqual(perm["*"], "deny", f"{agent_id}: permission['*'] must be 'deny'")

    def test_orchestrator_permissions(self) -> None:
        fm, _ = parse_agent_markdown(AGENT_SPECS["orchestrator"]["path"])
        perm = fm["permission"]
        for denied in ("*", "edit", "bash", "read", "grep", "glob", "list", "webfetch"):
            self.assertEqual(perm.get(denied), "deny", f"orchestrator.{denied} must be deny")
        task = perm.get("task")
        self.assertIsInstance(task, dict, "orchestrator.task must be a mapping")
        task_keys = list(task.keys())
        self.assertEqual(task_keys[0], "*", "orchestrator.task['*'] must appear first")
        self.assertEqual(task["*"], "deny", "orchestrator.task['*'] must be deny")
        allowed_subagents = {k: v for k, v in task.items() if k != "*"}
        self.assertEqual(set(allowed_subagents.keys()), set(SUBAGENT_IDS))
        for subagent_id, verdict in allowed_subagents.items():
            self.assertEqual(verdict, "allow", f"orchestrator.task[{subagent_id}] must be allow")

    def test_advisor_permissions(self) -> None:
        fm, _ = parse_agent_markdown(AGENT_SPECS["advisor"]["path"])
        perm = fm["permission"]
        for denied in ("*", "edit", "bash", "read", "grep", "glob", "list", "webfetch", "task"):
            self.assertEqual(perm.get(denied), "deny", f"advisor.{denied} must be deny")

    def test_explorer_permissions(self) -> None:
        fm, _ = parse_agent_markdown(AGENT_SPECS["explorer"]["path"])
        perm = fm["permission"]
        for denied in ("*", "edit", "bash", "webfetch", "task"):
            self.assertEqual(perm.get(denied), "deny", f"explorer.{denied} must be deny")
        for allowed in ("grep", "glob", "list"):
            self.assertEqual(perm.get(allowed), "allow", f"explorer.{allowed} must be allow")
        self.assertIsInstance(perm.get("read"), dict)
        self.assertEqual(list(perm["read"].items()), EXPECTED_READ_RULES)

    def test_editor_permissions(self) -> None:
        fm, _ = parse_agent_markdown(AGENT_SPECS["editor"]["path"])
        perm = fm["permission"]
        for denied in ("*", "bash", "grep", "glob", "list", "webfetch", "task"):
            self.assertEqual(perm.get(denied), "deny", f"editor.{denied} must be deny")
        self.assertEqual(perm.get("edit"), "allow")
        self.assertIsInstance(perm.get("read"), dict)
        self.assertEqual(list(perm["read"].items()), EXPECTED_READ_RULES)

    def test_git_manager_permissions(self) -> None:
        fm, _ = parse_agent_markdown(AGENT_SPECS["git-manager"]["path"])
        perm = fm["permission"]
        for denied in ("*", "edit", "read", "grep", "glob", "list", "webfetch", "task"):
            self.assertEqual(perm.get(denied), "deny", f"git-manager.{denied} must be deny")
        bash = perm.get("bash")
        self.assertIsInstance(bash, dict, "git-manager.bash must be a mapping")
        bash_keys = list(bash.keys())
        self.assertEqual(bash_keys[0], "*", "git-manager.bash['*'] must appear first")
        self.assertEqual(bash["*"], "deny", "git-manager.bash['*'] must be deny")
        allowed_cmds = {k: v for k, v in bash.items() if k != "*"}
        self.assertEqual(set(allowed_cmds.keys()), {"git *", "git"})
        for pattern, verdict in allowed_cmds.items():
            self.assertEqual(verdict, "allow", f"git-manager.bash[{pattern!r}] must be allow")

    def test_tester_permissions(self) -> None:
        fm, _ = parse_agent_markdown(AGENT_SPECS["tester"]["path"])
        perm = fm["permission"]
        for denied in ("*", "edit", "read", "grep", "glob", "list", "webfetch", "task"):
            self.assertEqual(perm.get(denied), "deny", f"tester.{denied} must be deny")
        self.assertEqual(perm.get("bash"), "allow")


class TestDispatchTemplates(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        _, cls.body = parse_agent_markdown(AGENT_SPECS["orchestrator"]["path"])
        cls.blocks = extract_four_backtick_blocks(cls.body)

    def _find_template_block(self, placeholders: tuple[str, ...]) -> str:
        matches = [
            content
            for info, content in self.blocks
            if info.lower() == "markdown" and all(ph in content for ph in placeholders)
        ]
        self.assertEqual(
            len(matches),
            1,
            f"Expected exactly 1 ````markdown block containing {placeholders}, found {len(matches)}",
        )
        return matches[0]

    def test_all_five_templates_fenced_and_balanced(self) -> None:
        markdown_blocks = [content for info, content in self.blocks if info.lower() == "markdown"]
        self.assertGreaterEqual(len(markdown_blocks), 5)
        for idx, content in enumerate(markdown_blocks):
            triple_fence_lines = [
                line.strip() for line in content.splitlines() if line.strip().startswith("```")
            ]
            self.assertEqual(
                len(triple_fence_lines) % 2,
                0,
                f"Template block #{idx} has unbalanced nested triple-backtick fences: {triple_fence_lines}",
            )

    def test_advisor_template_contents(self) -> None:
        block = self._find_template_block(TEMPLATE_PLACEHOLDERS["Advisor"])
        self.assertIn("Explorer", block)
        self.assertIn('"continue"', block)
        self.assertIn('"escalate_to_user"', block)

    def test_explorer_template_contents(self) -> None:
        block = self._find_template_block(TEMPLATE_PLACEHOLDERS["Explorer"])
        self.assertIn("start_line", block)
        self.assertIn("end_line", block)
        self.assertIn("oldString", block)
        self.assertIn("dependencies", block.lower())

    def test_editor_template_contents(self) -> None:
        block = self._find_template_block(TEMPLATE_PLACEHOLDERS["Editor"])
        self.assertIn("```{{lang}}", block)
        self.assertIn("anchor_not_found", block)
        self.assertIn("ambiguous_anchor", block)
        self.assertIn("file_already_exists", block)
        self.assertIn("touched_files", block)
        self.assertIn('status: "error"', block)
        self.assertIn('next_action: "continue"', block)

    def test_git_manager_template_contents(self) -> None:
        block = self._find_template_block(TEMPLATE_PLACEHOLDERS["Git Manager"])
        for mode in GIT_MODES:
            self.assertIn(mode, block)
        self.assertIn("Commit Message Format", block)
        self.assertIn("git_conflict", block)
        self.assertIn("dirty_worktree", block)
        self.assertIn("consult_advisor", block)
        self.assertIn("{{base_branch}}", block)

    def test_tester_template_contents(self) -> None:
        block = self._find_template_block(TEMPLATE_PLACEHOLDERS["Tester"])
        self.assertIn("```bash", block)
        self.assertIn("ready_to_merge", block)
        self.assertIn('"continue"', block)
        self.assertIn('"retry"', block)
        self.assertIn('"consult_advisor"', block)
        self.assertIn("Do not modify source files or test files", block)


class TestCrossAgentContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bodies: dict[str, str] = {}
        for agent_id, spec in AGENT_SPECS.items():
            _, cls.bodies[agent_id] = parse_agent_markdown(spec["path"])

    def test_json_report_schema_present_and_consistent_everywhere(self) -> None:
        for agent_id, body in self.bodies.items():
            with self.subTest(agent=agent_id):
                json_blocks = extract_json_code_blocks(body)
                self.assertTrue(
                    json_blocks,
                    f"{agent_id}: must include a ```json block defining the worker report schema",
                )
                schema_text = "\n".join(json_blocks)
                for field in JSON_REPORT_FIELDS:
                    self.assertIn(f'"{field}"', schema_text, f"{agent_id}: missing JSON field {field}")
                for err_field in ("code", "message", "recoverable"):
                    self.assertIn(f'"{err_field}"', schema_text, f"{agent_id}: missing error field {err_field}")
                for status in STATUS_VALUES:
                    self.assertIn(status, body, f"{agent_id}: missing status enum value {status}")
                for action in NEXT_ACTION_VALUES:
                    self.assertIn(action, body, f"{agent_id}: missing next_action enum value {action}")

                canonical_name = AGENT_SPECS[agent_id]["canonical_name"]
                if canonical_name is not None:
                    self.assertIn(canonical_name, body)

    def test_orchestrator_behavioral_contracts(self) -> None:
        body = self.bodies["orchestrator"]
        lower = body.lower()

        # Subagent roster & OpenCode ID mapping
        for subagent_id in SUBAGENT_IDS:
            self.assertRegex(body, rf"\b{re.escape(subagent_id)}\b")
        for name in SUBAGENT_CANONICAL_NAMES:
            self.assertIn(name, body)

        # Pre-dispatch validation rules (Section 6)
        for token in (
            "task_id",
            "attempt",
            "max_retries",
            "file_path",
            "old_string",
            "new_string",
            "branch",
            "base_branch",
            "mode",
            "touched_files_list",
            "test_scope",
            "targeted",
            "full_suite",
            "create_branch",
            "commit_and_push",
            "merge_and_cleanup",
        ):
            self.assertIn(token, body, f"orchestrator.md missing pre-dispatch check token: {token}")

        # 6-phase execution flow (Section 7)
        for phase_keyword in (
            "Intake",
            "Branch",
            "Modification",
            "Verification",
            "Commit",
            "Final Report",
        ):
            self.assertIn(phase_keyword.lower(), lower, f"orchestrator.md missing phase: {phase_keyword}")
        self.assertIn("ready_to_merge", body)

        # Rate-limit optimizations: concurrency cap (<=3), fence stripping, self-sufficient planning
        self.assertRegex(lower, r"at most\s+\*\*?3\*\*?")
        self.assertRegex(lower, r"strip.*fence|markdown code fence")
        self.assertRegex(lower, r"reserve.*advisor|not call.*advisor.*default")

        # Malformed-output recovery, parallel tracking, retry budgets, and Advisor self-loop prevention
        self.assertIn("parent_task_id", body)
        self.assertIn("advisor_consultations", body)
        self.assertIn("consult_advisor", body)
        self.assertIn("escalate_to_user", body)
        self.assertIn("anchor_not_found", body)
        self.assertIn("ambiguous_anchor", body)
        self.assertRegex(lower, r"malformed|invalid json|non-json")
        self.assertRegex(lower, r"parallel|concurrent")
        self.assertRegex(lower, r"worktree|serialize")
        self.assertRegex(
            lower,
            r"(?s)self-loop|never\s+route[\s\S]{0,160}advisor[\s\S]{0,160}consult_advisor|advisor[\s\S]{0,160}escalate_to_user",
        )

    def test_subagent_role_specific_contracts(self) -> None:
        advisor = self.bodies["advisor"]
        self.assertIn("Explorer", advisor)
        self.assertIn("continue", advisor)
        self.assertIn("escalate_to_user", advisor)

        explorer = self.bodies["explorer"]
        self.assertIn("start_line", explorer)
        self.assertIn("end_line", explorer)
        self.assertIn("oldString", explorer)
        self.assertIn("read-only", explorer.lower())
        self.assertIn("tier 1", explorer.lower())

        editor = self.bodies["editor"]
        self.assertIn("oldString", editor)
        self.assertIn("newString", editor)
        self.assertIn("anchor_not_found", editor)
        self.assertIn("ambiguous_anchor", editor)
        self.assertIn("file_already_exists", editor)
        self.assertIn("write", editor.lower())
        self.assertIn("batched", editor.lower())
        self.assertIn("touched_files", editor)

        git_mgr = self.bodies["git-manager"]
        for mode in GIT_MODES:
            self.assertIn(mode, git_mgr)
        for commit_type in COMMIT_TYPES:
            self.assertRegex(git_mgr, rf"(?m)\b{re.escape(commit_type)}\b")
        self.assertIn("BREAKING CHANGE:", git_mgr)
        self.assertIn("git commit -F - <<'EOF'", git_mgr)
        self.assertIn("&&", git_mgr)
        self.assertIn("git_conflict", git_mgr)
        self.assertIn("dirty_worktree", git_mgr)
        self.assertIn("base_branch", git_mgr)
        self.assertRegex(
            git_mgr,
            r"(?is)(?:create_branch[\s\S]{0,200}continue|continue[\s\S]{0,200}create_branch)",
        )
        self.assertRegex(
            git_mgr,
            r"(?is)(?:commit_and_push[\s\S]{0,200}continue|continue[\s\S]{0,200}commit_and_push)",
        )
        self.assertRegex(
            git_mgr,
            r"(?is)(?:merge_and_cleanup[\s\S]{0,200}complete|complete[\s\S]{0,200}merge_and_cleanup)",
        )

        tester = self.bodies["tester"]
        self.assertIn("targeted", tester)
        self.assertIn("full_suite", tester)
        self.assertIn("ready_to_merge", tester)
        self.assertIn("retry", tester)
        self.assertIn("consult_advisor", tester)
        self.assertRegex(
            tester.lower(),
            r"without modifying|do not modify|never modify|prohibited from creating, editing",
        )


OPENCODE_BIN = shutil.which("opencode")


@unittest.skipUnless(OPENCODE_BIN is not None, "opencode CLI not found on PATH")
class TestOpenCodeCliIntegration(unittest.TestCase):
    def test_opencode_debug_agents_discovers_and_compiles_all_six_agents(self) -> None:
        assert OPENCODE_BIN is not None
        tmp_dir_obj = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp_dir_obj.cleanup)
        tmp_root = Path(tmp_dir_obj.name)

        git_bin = shutil.which("git")
        if git_bin:
            git_init = subprocess.run(
                [git_bin, "init"],
                cwd=str(tmp_root),
                capture_output=True,
                text=True,
                check=False,
            )
            if git_init.returncode != 0:
                (tmp_root / ".git").mkdir(exist_ok=True)
        else:
            (tmp_root / ".git").mkdir(exist_ok=True)

        agents_dir = tmp_root / ".opencode" / "agents"
        agents_dir.mkdir(parents=True, exist_ok=True)
        for agent_id, spec in AGENT_SPECS.items():
            shutil.copy2(spec["path"], agents_dir / f"{agent_id}.md")

        proc = run_opencode_debug_agents(OPENCODE_BIN, tmp_root)
        self.assertEqual(
            proc.returncode,
            0,
            f"opencode debug agents failed (exit {proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )

        compiled = json.loads(proc.stdout)
        self.assertIsInstance(compiled, list)
        by_id = {entry["id"]: entry for entry in compiled if isinstance(entry, dict) and "id" in entry}

        for agent_id, spec in AGENT_SPECS.items():
            with self.subTest(agent=agent_id):
                self.assertIn(agent_id, by_id, f"opencode did not compile agent {agent_id}")
                entry = by_id[agent_id]
                self.assertEqual(entry.get("mode"), spec["mode"])
                self.assertTrue(entry.get("description", "").strip())

                rules = entry.get("permissions", [])
                self.assertIsInstance(rules, list)

                # Verify explicit compiled permission entries & effective last-match-wins verdicts
                if agent_id == "orchestrator":
                    self.assertIn({"action": "subagent", "resource": "*", "effect": "deny"}, rules)
                    for subagent_id in SUBAGENT_IDS:
                        self.assertIn(
                            {"action": "subagent", "resource": subagent_id, "effect": "allow"}, rules
                        )
                    for denied_tool in ("edit", "shell", "read", "grep", "glob", "list", "webfetch"):
                        self.assertEqual(evaluate_opencode_permissions(rules, denied_tool), "deny")
                    for subagent_id in SUBAGENT_IDS:
                        self.assertEqual(
                            evaluate_opencode_permissions(rules, "subagent", subagent_id), "allow"
                        )
                    self.assertEqual(
                        evaluate_opencode_permissions(rules, "subagent", "unlisted-agent"), "deny"
                    )
                elif agent_id == "advisor":
                    for denied_tool in ("edit", "shell", "read", "grep", "glob", "list", "webfetch", "subagent"):
                        self.assertEqual(evaluate_opencode_permissions(rules, denied_tool), "deny")
                elif agent_id == "explorer":
                    self.assertIn({"action": "read", "resource": "*.env", "effect": "deny"}, rules)
                    self.assertIn({"action": "read", "resource": "*.env.*", "effect": "deny"}, rules)
                    self.assertIn({"action": "read", "resource": "*.env.example", "effect": "allow"}, rules)
                    for denied_tool in ("edit", "shell", "webfetch", "subagent"):
                        self.assertEqual(evaluate_opencode_permissions(rules, denied_tool), "deny")
                    for allowed_tool in ("grep", "glob", "list"):
                        self.assertEqual(evaluate_opencode_permissions(rules, allowed_tool), "allow")
                    self.assertEqual(evaluate_opencode_permissions(rules, "read", "src/app.py"), "allow")
                    self.assertEqual(evaluate_opencode_permissions(rules, "read", ".env"), "deny")
                    self.assertEqual(evaluate_opencode_permissions(rules, "read", ".env.local"), "deny")
                    self.assertEqual(evaluate_opencode_permissions(rules, "read", ".env.example"), "allow")
                elif agent_id == "editor":
                    self.assertIn({"action": "read", "resource": "*.env", "effect": "deny"}, rules)
                    self.assertIn({"action": "read", "resource": "*.env.*", "effect": "deny"}, rules)
                    self.assertIn({"action": "read", "resource": "*.env.example", "effect": "allow"}, rules)
                    for denied_tool in ("shell", "grep", "glob", "list", "webfetch", "subagent"):
                        self.assertEqual(evaluate_opencode_permissions(rules, denied_tool), "deny")
                    self.assertEqual(evaluate_opencode_permissions(rules, "edit", "src/app.py"), "allow")
                    self.assertEqual(evaluate_opencode_permissions(rules, "read", "src/app.py"), "allow")
                    self.assertEqual(evaluate_opencode_permissions(rules, "read", ".env"), "deny")
                    self.assertEqual(evaluate_opencode_permissions(rules, "read", ".env.local"), "deny")
                    self.assertEqual(evaluate_opencode_permissions(rules, "read", ".env.example"), "allow")
                elif agent_id == "git-manager":
                    self.assertIn({"action": "shell", "resource": "*", "effect": "deny"}, rules)
                    self.assertIn({"action": "shell", "resource": "git *", "effect": "allow"}, rules)
                    for denied_tool in ("edit", "read", "grep", "glob", "list", "webfetch", "subagent"):
                        self.assertEqual(evaluate_opencode_permissions(rules, denied_tool), "deny")
                    self.assertEqual(evaluate_opencode_permissions(rules, "shell", "git status"), "allow")
                    self.assertEqual(evaluate_opencode_permissions(rules, "shell", "git"), "allow")
                    self.assertEqual(evaluate_opencode_permissions(rules, "shell", "rm -rf /"), "deny")
                elif agent_id == "tester":
                    self.assertIn({"action": "shell", "resource": "*", "effect": "allow"}, rules)
                    for denied_tool in ("edit", "read", "grep", "glob", "list", "webfetch", "subagent"):
                        self.assertEqual(evaluate_opencode_permissions(rules, denied_tool), "deny")
                    self.assertEqual(
                        evaluate_opencode_permissions(rules, "shell", "python -m unittest"), "allow"
                    )


if __name__ == "__main__":
    unittest.main()
