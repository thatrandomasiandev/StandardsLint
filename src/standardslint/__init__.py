"""Multi-agency ICD/spec linter for aerospace interface contracts."""

__version__ = "0.1.0"

from standardslint.conflicts import ConflictExplainer
from standardslint.engine import LintEngine, LintFinding, LintReport, Severity
from standardslint.parser import InterfaceSpec, parse_spec_file, parse_spec_text

__all__ = [
    "__version__",
    "ConflictExplainer",
    "InterfaceSpec",
    "LintEngine",
    "LintFinding",
    "LintReport",
    "Severity",
    "parse_spec_file",
    "parse_spec_text",
]
