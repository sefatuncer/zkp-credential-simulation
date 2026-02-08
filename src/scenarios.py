"""
Scenario Definitions for ZKP Credential Simulation

Defines the three selective disclosure scenarios used in the paper:
- S1: Degree Proof (attribute reveal)
- S2: GPA Threshold (range/predicate proof)
- S3: Date Range (dual range/predicate proof)
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
from enum import Enum


class ScenarioType(Enum):
    """Types of selective disclosure scenarios."""
    DEGREE_PROOF = "s1"
    GPA_THRESHOLD = "s2"
    DATE_RANGE = "s3"


@dataclass
class Scenario:
    """
    Represents a selective disclosure scenario.

    Attributes:
        name: Scenario identifier (s1, s2, s3)
        description: Human-readable description
        revealed_attributes: List of attributes to disclose
        hidden_attributes: List of attributes to hide
        predicates: List of predicate conditions
    """
    name: str
    description: str
    revealed_attributes: List[str] = field(default_factory=list)
    hidden_attributes: List[str] = field(default_factory=list)
    predicates: List[Dict] = field(default_factory=list)

    @property
    def num_revealed(self) -> int:
        return len(self.revealed_attributes)

    @property
    def num_hidden(self) -> int:
        return len(self.hidden_attributes)

    @property
    def num_predicates(self) -> int:
        return len(self.predicates)

    @property
    def total_attributes(self) -> int:
        return self.num_revealed + self.num_hidden


# Academic Credential Schema
ACADEMIC_CREDENTIAL_SCHEMA = {
    "schema_name": "AcademicDegree",
    "schema_version": "1.0",
    "attributes": [
        "holder_did",
        "university_name",
        "degree_type",
        "field_of_study",
        "gpa",
        "graduation_date",
        "student_id",
    ]
}


# Predefined Scenarios
S1_DEGREE_PROOF = Scenario(
    name="s1",
    description="Prove valid degree from specific university without revealing personal details",
    revealed_attributes=["university_name", "degree_type"],
    hidden_attributes=["holder_did", "field_of_study", "gpa", "graduation_date", "student_id"],
    predicates=[],
)

S2_GPA_THRESHOLD = Scenario(
    name="s2",
    description="Prove GPA meets minimum threshold (>= 3.0) without revealing exact value",
    revealed_attributes=[],
    hidden_attributes=ACADEMIC_CREDENTIAL_SCHEMA["attributes"],
    predicates=[
        {
            "name": "gpa_threshold",
            "attribute": "gpa",
            "operator": ">=",
            "value": 30,  # Scaled: 3.0 * 10
            "description": "GPA >= 3.0",
        }
    ],
)

S3_DATE_RANGE = Scenario(
    name="s3",
    description="Prove graduation within date range (2020-2024) without revealing exact date",
    revealed_attributes=[],
    hidden_attributes=ACADEMIC_CREDENTIAL_SCHEMA["attributes"],
    predicates=[
        {
            "name": "grad_after_2020",
            "attribute": "graduation_date",
            "operator": ">=",
            "value": 20200101,  # YYYYMMDD format
            "description": "Graduated on or after Jan 1, 2020",
        },
        {
            "name": "grad_before_2025",
            "attribute": "graduation_date",
            "operator": "<=",
            "value": 20241231,  # YYYYMMDD format
            "description": "Graduated on or before Dec 31, 2024",
        },
    ],
)


# Scenario registry
SCENARIOS: Dict[str, Scenario] = {
    "s1": S1_DEGREE_PROOF,
    "s2": S2_GPA_THRESHOLD,
    "s3": S3_DATE_RANGE,
}


class ScenarioRunner:
    """
    Runs simulations for all scenarios using both ZKP models.
    """

    def __init__(self, bulletproofs_model, cl_signatures_model):
        """
        Initialize the scenario runner.

        Args:
            bulletproofs_model: BulletproofsModel instance
            cl_signatures_model: CLSignaturesModel instance
        """
        self.bp_model = bulletproofs_model
        self.cl_model = cl_signatures_model
        self.scenarios = SCENARIOS

    def run_scenario(self, scenario_name: str) -> Dict:
        """
        Run a single scenario with both models.

        Args:
            scenario_name: One of 's1', 's2', 's3'

        Returns:
            Dict with results from both models
        """
        if scenario_name not in self.scenarios:
            raise ValueError(f"Unknown scenario: {scenario_name}")

        scenario = self.scenarios[scenario_name]

        bp_results = self.bp_model.simulate_scenario(scenario_name)
        cl_results = self.cl_model.simulate_scenario(scenario_name)

        return {
            'scenario': scenario_name,
            'description': scenario.description,
            'bulletproofs': bp_results,
            'cl_signatures': cl_results,
            'comparison': {
                'gen_speedup': cl_results['proof_gen_ms'] / bp_results['proof_gen_ms'],
                'ver_speedup': cl_results['verification_ms'] / bp_results['verification_ms'],
                'size_ratio': bp_results['proof_size_bytes'] / cl_results['proof_size_bytes'],
            }
        }

    def run_all_scenarios(self) -> List[Dict]:
        """
        Run all scenarios.

        Returns:
            List of results for all scenarios
        """
        return [self.run_scenario(name) for name in ['s1', 's2', 's3']]

    def run_iterations(
        self,
        scenario_name: str,
        iterations: int = 1000,
        warmup: int = 100
    ) -> Dict:
        """
        Run multiple iterations for statistical analysis.

        Args:
            scenario_name: Scenario to run
            iterations: Number of measurement iterations
            warmup: Number of warmup iterations (discarded)

        Returns:
            Dict with arrays of measurements
        """
        import numpy as np

        bp_gen = []
        bp_ver = []
        cl_gen = []
        cl_ver = []

        # Warmup (not recorded)
        for _ in range(warmup):
            self.bp_model.simulate_scenario(scenario_name)
            self.cl_model.simulate_scenario(scenario_name)

        # Actual measurements
        for _ in range(iterations):
            bp = self.bp_model.simulate_scenario(scenario_name)
            cl = self.cl_model.simulate_scenario(scenario_name)

            bp_gen.append(bp['proof_gen_ms'])
            bp_ver.append(bp['verification_ms'])
            cl_gen.append(cl['proof_gen_ms'])
            cl_ver.append(cl['verification_ms'])

        return {
            'scenario': scenario_name,
            'iterations': iterations,
            'bulletproofs': {
                'proof_gen_ms': np.array(bp_gen),
                'verification_ms': np.array(bp_ver),
                'proof_size_bytes': self.bp_model.observed[scenario_name]['size'],
            },
            'cl_signatures': {
                'proof_gen_ms': np.array(cl_gen),
                'verification_ms': np.array(cl_ver),
                'proof_size_bytes': self.cl_model.observed[scenario_name]['size'],
            },
        }


def get_scenario(name: str) -> Scenario:
    """Get a scenario by name."""
    if name not in SCENARIOS:
        raise ValueError(f"Unknown scenario: {name}. Available: {list(SCENARIOS.keys())}")
    return SCENARIOS[name]


def list_scenarios() -> List[str]:
    """List all available scenario names."""
    return list(SCENARIOS.keys())


def scenario_summary() -> str:
    """Return a formatted summary of all scenarios."""
    lines = ["Scenario Summary", "=" * 50]
    for name, scenario in SCENARIOS.items():
        lines.append(f"\n{name.upper()}: {scenario.description}")
        lines.append(f"  Revealed: {scenario.revealed_attributes or 'None'}")
        lines.append(f"  Hidden: {scenario.num_hidden} attributes")
        if scenario.predicates:
            for p in scenario.predicates:
                lines.append(f"  Predicate: {p['description']}")
    return "\n".join(lines)
