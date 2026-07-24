"""Focused deterministic tests for closed deployment backend selection."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))

from package_testkit import validate_deployment_links


class DeploymentClosureTests(unittest.TestCase):
    def validate(self, selected_modules: list[str], selected_backends: list[dict]) -> object:
        package = SimpleNamespace(
            manifest={"package_id": "package.synthetic"},
            deployments=[
                {
                    "package_id": "package.synthetic",
                    "selected_modules": selected_modules,
                    "selected_backends": selected_backends,
                }
            ],
        )
        modules = {
            "module.alpha": {
                "module_id": "module.alpha",
                "platform_support": ["backend.cpu"],
            },
            "module.beta": {
                "module_id": "module.beta",
                "platform_support": ["backend.portable"],
            },
        }
        checks = []
        validate_deployment_links(
            "validation.package.synthetic",
            package,
            {"modules": set(modules)},
            modules,
            checks,
        )
        self.assertEqual(len(checks), 1)
        return checks[0]

    def test_exact_one_to_one_selection_passes(self) -> None:
        check = self.validate(
            ["module.alpha", "module.beta"],
            [
                {"module_id": "module.alpha", "backend_id": "backend.cpu"},
                {"module_id": "module.beta", "backend_id": "backend.portable"},
            ],
        )
        self.assertEqual(check.status, "pass")

    def test_missing_and_ambient_backend_selections_fail(self) -> None:
        check = self.validate(
            ["module.alpha"],
            [{"module_id": "module.beta", "backend_id": "backend.portable"}],
        )
        self.assertEqual(check.status, "fail")
        self.assertIn("missing-backend-selection:module.alpha", check.evidence)
        self.assertIn("ambient-backend-selection:module.beta", check.evidence)

    def test_duplicate_module_and_backend_selections_fail(self) -> None:
        check = self.validate(
            ["module.alpha", "module.alpha"],
            [
                {"module_id": "module.alpha", "backend_id": "backend.cpu"},
                {"module_id": "module.alpha", "backend_id": "backend.cpu"},
            ],
        )
        self.assertEqual(check.status, "fail")
        self.assertIn("duplicate-selected-module:module.alpha", check.evidence)
        self.assertIn("duplicate-backend-selection:module.alpha", check.evidence)

    def test_unknown_module_and_unsupported_backend_fail(self) -> None:
        check = self.validate(
            ["module.alpha", "module.unknown"],
            [
                {"module_id": "module.alpha", "backend_id": "backend.unsupported"},
                {"module_id": "module.unknown", "backend_id": "backend.cpu"},
            ],
        )
        self.assertEqual(check.status, "fail")
        self.assertIn("unknown-selected-module:module.unknown", check.evidence)
        self.assertIn("unknown-backend-module:module.unknown", check.evidence)
        self.assertIn("unsupported-backend:module.alpha:backend.unsupported", check.evidence)


if __name__ == "__main__":
    unittest.main()
