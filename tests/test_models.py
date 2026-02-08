"""
Unit Tests for ZKP Credential Simulation Models

Tests the Bulletproofs and CL Signatures simulation models
to ensure correctness and reproducibility.
"""

import pytest
import numpy as np
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.bulletproofs_model import BulletproofsModel, BulletproofsConfig
from src.cl_signatures_model import CLSignaturesModel, CLSignaturesConfig
from src.scenarios import (
    Scenario, ScenarioRunner,
    S1_DEGREE_PROOF, S2_GPA_THRESHOLD, S3_DATE_RANGE,
    get_scenario, list_scenarios
)


class TestBulletproofsModel:
    """Tests for BulletproofsModel."""

    def test_initialization(self):
        """Test model initialization with default config."""
        model = BulletproofsModel()
        assert model.config is not None
        assert model.rng is not None

    def test_initialization_with_config(self):
        """Test model initialization with custom config."""
        config = BulletproofsConfig(
            base_generation_ms=0.5,
            variance_percent=5.0
        )
        model = BulletproofsModel(config=config)
        assert model.config.base_generation_ms == 0.5
        assert model.config.variance_percent == 5.0

    def test_reproducibility(self):
        """Test that same seed produces same results."""
        model1 = BulletproofsModel(seed=42)
        model2 = BulletproofsModel(seed=42)

        result1 = model1.simulate_scenario('s1')
        result2 = model2.simulate_scenario('s1')

        assert result1['proof_gen_ms'] == result2['proof_gen_ms']
        assert result1['verification_ms'] == result2['verification_ms']

    def test_proof_size_deterministic(self):
        """Test that proof size is deterministic."""
        model = BulletproofsModel()

        result1 = model.simulate_scenario('s1')
        result2 = model.simulate_scenario('s1')

        assert result1['proof_size_bytes'] == result2['proof_size_bytes']

    def test_scenario_s1(self):
        """Test S1 scenario results are reasonable."""
        model = BulletproofsModel(seed=42)
        result = model.simulate_scenario('s1')

        # Check values are in expected range (observed: 467ms gen, 82ms ver)
        assert 300 < result['proof_gen_ms'] < 700
        assert 50 < result['verification_ms'] < 150
        assert result['proof_size_bytes'] > 0

    def test_scenario_s2(self):
        """Test S2 scenario results are reasonable."""
        model = BulletproofsModel(seed=42)
        result = model.simulate_scenario('s2')

        # Check values are in expected range (observed: 634ms gen, 91ms ver)
        assert 400 < result['proof_gen_ms'] < 900
        assert 60 < result['verification_ms'] < 150

    def test_scenario_s3(self):
        """Test S3 scenario results are reasonable."""
        model = BulletproofsModel(seed=42)
        result = model.simulate_scenario('s3')

        # Check values are in expected range (observed: 798ms gen, 108ms ver)
        assert 500 < result['proof_gen_ms'] < 1100
        assert 70 < result['verification_ms'] < 180

    def test_invalid_scenario(self):
        """Test that invalid scenario raises error."""
        model = BulletproofsModel()
        with pytest.raises(ValueError):
            model.simulate_scenario('invalid')

    def test_proof_gen_time_positive(self):
        """Test that proof generation time is always positive."""
        model = BulletproofsModel(seed=42)
        for _ in range(100):
            result = model.simulate_scenario('s1')
            assert result['proof_gen_ms'] > 0


class TestCLSignaturesModel:
    """Tests for CLSignaturesModel."""

    def test_initialization(self):
        """Test model initialization with default config."""
        model = CLSignaturesModel()
        assert model.config is not None
        assert model.rng is not None

    def test_reproducibility(self):
        """Test that same seed produces same results."""
        model1 = CLSignaturesModel(seed=42)
        model2 = CLSignaturesModel(seed=42)

        result1 = model1.simulate_scenario('s1')
        result2 = model2.simulate_scenario('s1')

        assert result1['proof_gen_ms'] == result2['proof_gen_ms']

    def test_scenario_s1(self):
        """Test S1 scenario results are reasonable."""
        model = CLSignaturesModel(seed=42)
        result = model.simulate_scenario('s1')

        # Check values are in expected range (observed: 2134ms gen, 1156ms ver)
        assert 1500 < result['proof_gen_ms'] < 3000
        assert 800 < result['verification_ms'] < 1600

    def test_cl_slower_than_bulletproofs(self):
        """Test that CL is slower than Bulletproofs (as expected)."""
        bp_model = BulletproofsModel(seed=42)
        cl_model = CLSignaturesModel(seed=42)

        for scenario in ['s1', 's2', 's3']:
            bp_result = bp_model.simulate_scenario(scenario)
            cl_result = cl_model.simulate_scenario(scenario)

            # CL should be slower for proof generation
            assert cl_result['proof_gen_ms'] > bp_result['proof_gen_ms']

    def test_cl_smaller_proof_size(self):
        """Test that CL has smaller proof size than Bulletproofs."""
        bp_model = BulletproofsModel()
        cl_model = CLSignaturesModel()

        for scenario in ['s1', 's2', 's3']:
            bp_result = bp_model.simulate_scenario(scenario)
            cl_result = cl_model.simulate_scenario(scenario)

            # CL should have smaller proofs
            assert cl_result['proof_size_bytes'] < bp_result['proof_size_bytes']

    def test_predicate_types(self):
        """Test predicate types method."""
        model = CLSignaturesModel()
        types = model.predicate_types()

        assert '>=' in types
        assert '<=' in types
        assert '>' in types
        assert '<' in types

    def test_integer_scaling_example(self):
        """Test integer scaling documentation."""
        model = CLSignaturesModel()
        examples = model.integer_scaling_example()

        assert 'gpa' in examples
        assert 'graduation_date' in examples
        assert examples['gpa']['scaled'] == 35
        assert examples['graduation_date']['scaled'] == 20240615


class TestScenarios:
    """Tests for scenario definitions."""

    def test_s1_definition(self):
        """Test S1 scenario definition."""
        assert S1_DEGREE_PROOF.name == 's1'
        assert len(S1_DEGREE_PROOF.revealed_attributes) == 2
        assert 'university_name' in S1_DEGREE_PROOF.revealed_attributes
        assert len(S1_DEGREE_PROOF.predicates) == 0

    def test_s2_definition(self):
        """Test S2 scenario definition."""
        assert S2_GPA_THRESHOLD.name == 's2'
        assert len(S2_GPA_THRESHOLD.revealed_attributes) == 0
        assert len(S2_GPA_THRESHOLD.predicates) == 1
        assert S2_GPA_THRESHOLD.predicates[0]['attribute'] == 'gpa'

    def test_s3_definition(self):
        """Test S3 scenario definition."""
        assert S3_DATE_RANGE.name == 's3'
        assert len(S3_DATE_RANGE.revealed_attributes) == 0
        assert len(S3_DATE_RANGE.predicates) == 2

    def test_get_scenario(self):
        """Test get_scenario function."""
        s1 = get_scenario('s1')
        assert s1 == S1_DEGREE_PROOF

    def test_get_invalid_scenario(self):
        """Test get_scenario with invalid name."""
        with pytest.raises(ValueError):
            get_scenario('invalid')

    def test_list_scenarios(self):
        """Test list_scenarios function."""
        scenarios = list_scenarios()
        assert 's1' in scenarios
        assert 's2' in scenarios
        assert 's3' in scenarios
        assert len(scenarios) == 3


class TestScenarioRunner:
    """Tests for ScenarioRunner."""

    def test_run_scenario(self):
        """Test running a single scenario."""
        bp_model = BulletproofsModel(seed=42)
        cl_model = CLSignaturesModel(seed=42)
        runner = ScenarioRunner(bp_model, cl_model)

        result = runner.run_scenario('s1')

        assert 'scenario' in result
        assert 'bulletproofs' in result
        assert 'cl_signatures' in result
        assert 'comparison' in result

    def test_run_all_scenarios(self):
        """Test running all scenarios."""
        bp_model = BulletproofsModel(seed=42)
        cl_model = CLSignaturesModel(seed=42)
        runner = ScenarioRunner(bp_model, cl_model)

        results = runner.run_all_scenarios()

        assert len(results) == 3
        assert results[0]['scenario'] == 's1'
        assert results[1]['scenario'] == 's2'
        assert results[2]['scenario'] == 's3'

    def test_run_iterations(self):
        """Test running multiple iterations."""
        bp_model = BulletproofsModel(seed=42)
        cl_model = CLSignaturesModel(seed=42)
        runner = ScenarioRunner(bp_model, cl_model)

        result = runner.run_iterations('s1', iterations=100, warmup=10)

        assert result['iterations'] == 100
        assert len(result['bulletproofs']['proof_gen_ms']) == 100
        assert len(result['cl_signatures']['proof_gen_ms']) == 100

    def test_comparison_speedup(self):
        """Test comparison speedup calculation."""
        bp_model = BulletproofsModel(seed=42)
        cl_model = CLSignaturesModel(seed=42)
        runner = ScenarioRunner(bp_model, cl_model)

        result = runner.run_scenario('s1')

        # Speedup should be > 1 (BP is faster)
        assert result['comparison']['gen_speedup'] > 1
        assert result['comparison']['ver_speedup'] > 1


class TestStatistics:
    """Tests for statistical properties."""

    def test_variance_applied(self):
        """Test that variance is applied to measurements."""
        model = BulletproofsModel(seed=None)  # Random seed

        results = [model.simulate_scenario('s1')['proof_gen_ms'] for _ in range(100)]

        # Should have variance (not all same value)
        assert len(set(results)) > 1

        # Standard deviation should be reasonable
        std = np.std(results)
        assert std > 0
        assert std < 200  # Not too high

    def test_mean_close_to_observed(self):
        """Test that mean is close to observed values."""
        model = BulletproofsModel(seed=42)

        results = [model.simulate_scenario('s1')['proof_gen_ms'] for _ in range(1000)]
        mean = np.mean(results)

        # Should be within 20% of observed value (467ms)
        assert 370 < mean < 560


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
