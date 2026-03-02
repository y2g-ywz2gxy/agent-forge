import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from app.interfaces.cli.init_command import run_init_command


class ScaffoldInitSmokeTest(unittest.TestCase):
    def test_init_generates_structure_and_required_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir) / "demo-project"
            stdout = io.StringIO()

            run_init_command(
                target_dir=target,
                project_name="demo-project",
                template_name="runtime-minimal",
                output_func=lambda msg: stdout.write(f"{msg}\n"),
            )

            expected_paths = [
                "app/interfaces/http/routes",
                "app/application/use_cases",
                "app/domain",
                "app/adapters/runtime/agent_app.py",
                "app/main.py",
                "tests/smoke",
                "docs/architecture/contracts",
                "pyproject.toml",
                ".env.example",
                "README.md",
                ".templates/metadata.json",
            ]

            for rel_path in expected_paths:
                self.assertTrue((target / rel_path).exists(), rel_path)

            metadata = json.loads((target / ".templates/metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(metadata["template_name"], "runtime-minimal")
            self.assertEqual(metadata["template_version"], "1.0.0")
            self.assertEqual(metadata["template_scope"], "runtime-first-starter")

            readme = (target / "README.md").read_text(encoding="utf-8")
            self.assertIn("Template Version: 1.0.0", readme)
            self.assertIn("Template Scope: runtime-first-starter", readme)

    def test_dependency_versions_are_exactly_pinned(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir) / "demo-project"

            run_init_command(
                target_dir=target,
                project_name="demo-project",
                template_name="runtime-minimal",
            )

            pyproject = (target / "pyproject.toml").read_text(encoding="utf-8")
            self.assertIn('agentscope==1.0.16', pyproject)
            self.assertIn('agentscope-runtime==1.1.0', pyproject)
            dependency_lines = [line.strip() for line in pyproject.splitlines() if "agentscope" in line]
            self.assertTrue(all(">=" not in line and "^" not in line for line in dependency_lines))

    def test_init_reports_elapsed_time_within_budget(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir) / "demo-project"
            stdout = io.StringIO()

            run_init_command(
                target_dir=target,
                project_name="demo-project",
                template_name="runtime-minimal",
                output_func=lambda msg: stdout.write(f"{msg}\n"),
            )

            output = stdout.getvalue()
            self.assertIn("Elapsed", output)
            summary_line = [line for line in output.splitlines() if line.startswith("Elapsed:")][0]
            elapsed = float(summary_line.replace("Elapsed:", "").replace("s", "").strip())
            self.assertLessEqual(elapsed, 60.0)

    def test_generated_entry_can_bootstrap_and_return_basic_response(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir) / "demo-project"

            run_init_command(
                target_dir=target,
                project_name="demo-project",
                template_name="runtime-minimal",
            )

            # Provide a local stub so the generated project can be validated without network install.
            (target / "agentscope_runtime.py").write_text(
                "class AgentApp:\n"
                "    def init(self, fn):\n"
                "        return fn\n"
                "    def query(self, fn):\n"
                "        return fn\n"
                "    def shutdown(self, fn):\n"
                "        return fn\n",
                encoding="utf-8",
            )

            result = subprocess.run(
                [sys.executable, "-m", "app.main"],
                cwd=target,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("runtime ready: hello", result.stdout)

    def test_init_fails_for_non_empty_directory_without_force(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir) / "demo-project"
            target.mkdir(parents=True, exist_ok=True)
            (target / "keep.txt").write_text("keep", encoding="utf-8")

            with self.assertRaises(FileExistsError):
                run_init_command(
                    target_dir=target,
                    project_name="demo-project",
                    template_name="runtime-minimal",
                )


if __name__ == "__main__":
    unittest.main()
