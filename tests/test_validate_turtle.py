"""CLI coverage for the Turtle validator."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / "scripts" / "validate_turtle.py"
VALID_TURTLE = """\
@prefix : <https://example.test/ontology#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .

:ontology a owl:Ontology .
:Thing a owl:Class .
"""


class ValidateTurtleTests(unittest.TestCase):
    """Exercise validator outcomes through its command-line interface."""

    def run_validator(self, *documents: str) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as directory:
            paths = []
            for index, document in enumerate(documents):
                path = Path(directory) / f"document-{index}.ttl"
                path.write_text(document)
                paths.append(path)

            return subprocess.run(
                [sys.executable, VALIDATOR, *paths],
                capture_output=True,
                check=False,
                text=True,
            )

    def test_accepts_valid_turtle(self) -> None:
        result = self.run_validator(VALID_TURTLE)

        self.assertEqual(result.returncode, 0)
        self.assertIn("VALID", result.stdout)

    def test_rejects_malformed_turtle(self) -> None:
        result = self.run_validator("@prefix : <https://example.test/> .\n:broken :p .\n")

        self.assertEqual(result.returncode, 1)
        self.assertIn("INVALID", result.stdout)

    def test_rejects_missing_file(self) -> None:
        result = subprocess.run(
            [sys.executable, VALIDATOR, ROOT / "tests" / "missing.ttl"],
            capture_output=True,
            check=False,
            text=True,
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("INVALID", result.stdout)

    def test_validates_multiple_files(self) -> None:
        result = self.run_validator(VALID_TURTLE, VALID_TURTLE)

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.count("VALID"), 2)
