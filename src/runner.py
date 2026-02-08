"""
Main Simulation Runner

Entry point for running ZKP credential simulations.
Generates benchmark data for paper analysis.
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from .bulletproofs_model import BulletproofsModel, create_model as create_bp_model
from .cl_signatures_model import CLSignaturesModel, create_model as create_cl_model
from .scenarios import ScenarioRunner, scenario_summary, list_scenarios


def load_config(config_path: Optional[str] = None) -> dict:
    """Load configuration from JSON file."""
    if config_path is None:
        # Default config path
        config_path = Path(__file__).parent.parent / "config" / "parameters.json"

    with open(config_path, 'r') as f:
        return json.load(f)


def run_simulation(
    scenario: Optional[str] = None,
    iterations: int = 1000,
    warmup: int = 100,
    output_dir: Optional[str] = None,
    seed: int = 42,
    verbose: bool = True
) -> dict:
    """
    Run the ZKP credential simulation.

    Args:
        scenario: Specific scenario to run (s1, s2, s3) or None for all
        iterations: Number of iterations per scenario
        warmup: Warmup iterations (discarded)
        output_dir: Directory to save CSV results
        seed: Random seed for reproducibility
        verbose: Print progress information

    Returns:
        Dict containing all simulation results
    """
    if verbose:
        print("=" * 60)
        print("ZKP Credential Simulation")
        print("=" * 60)
        print(f"Iterations: {iterations}")
        print(f"Warmup: {warmup}")
        print(f"Random seed: {seed}")
        print()

    # Load configuration
    config = load_config()

    # Create models
    bp_model = create_bp_model(config.get('bulletproofs'), seed=seed)
    cl_model = create_cl_model(config.get('cl_signatures'), seed=seed)

    # Create scenario runner
    runner = ScenarioRunner(bp_model, cl_model)

    # Determine which scenarios to run
    scenarios_to_run = [scenario] if scenario else list_scenarios()

    results = {}

    for sc in scenarios_to_run:
        if verbose:
            print(f"Running scenario {sc.upper()}...")

        # Run iterations
        data = runner.run_iterations(sc, iterations, warmup)
        results[sc] = data

        if verbose:
            # Print summary statistics
            bp = data['bulletproofs']
            cl = data['cl_signatures']

            print(f"  Bulletproofs:")
            print(f"    Proof Gen: {np.mean(bp['proof_gen_ms']):.1f}ms (std: {np.std(bp['proof_gen_ms']):.1f})")
            print(f"    Verification: {np.mean(bp['verification_ms']):.1f}ms")
            print(f"    Proof Size: {bp['proof_size_bytes']} bytes")

            print(f"  CL Signatures:")
            print(f"    Proof Gen: {np.mean(cl['proof_gen_ms']):.1f}ms (std: {np.std(cl['proof_gen_ms']):.1f})")
            print(f"    Verification: {np.mean(cl['verification_ms']):.1f}ms")
            print(f"    Proof Size: {cl['proof_size_bytes']} bytes")

            # Speedup
            gen_speedup = np.mean(cl['proof_gen_ms']) / np.mean(bp['proof_gen_ms'])
            ver_speedup = np.mean(cl['verification_ms']) / np.mean(bp['verification_ms'])
            print(f"  Speedup (BP vs CL): Gen {gen_speedup:.1f}x, Ver {ver_speedup:.1f}x")
            print()

    # Save to CSV if output directory specified
    if output_dir:
        save_results(results, output_dir, verbose)

    return results


def save_results(results: dict, output_dir: str, verbose: bool = True):
    """Save simulation results to CSV files."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    for scenario, data in results.items():
        # Create DataFrame
        n = len(data['bulletproofs']['proof_gen_ms'])

        df = pd.DataFrame({
            'iteration': range(1, n + 1),
            'bp_proof_gen_ms': data['bulletproofs']['proof_gen_ms'],
            'bp_verification_ms': data['bulletproofs']['verification_ms'],
            'bp_proof_size_bytes': [data['bulletproofs']['proof_size_bytes']] * n,
            'cl_proof_gen_ms': data['cl_signatures']['proof_gen_ms'],
            'cl_verification_ms': data['cl_signatures']['verification_ms'],
            'cl_proof_size_bytes': [data['cl_signatures']['proof_size_bytes']] * n,
        })

        # Save
        filename = output_path / f"{scenario}_results.csv"
        df.to_csv(filename, index=False)

        if verbose:
            print(f"Saved: {filename}")


def compute_statistics(results: dict) -> dict:
    """Compute statistical measures for the results."""
    from scipy import stats

    statistics = {}

    for scenario, data in results.items():
        bp_gen = data['bulletproofs']['proof_gen_ms']
        cl_gen = data['cl_signatures']['proof_gen_ms']

        # T-test for proof generation
        t_stat, p_value = stats.ttest_ind(bp_gen, cl_gen)

        # Cohen's d effect size
        pooled_std = np.sqrt((np.var(bp_gen) + np.var(cl_gen)) / 2)
        cohens_d = (np.mean(cl_gen) - np.mean(bp_gen)) / pooled_std

        statistics[scenario] = {
            'bulletproofs': {
                'mean': np.mean(bp_gen),
                'std': np.std(bp_gen),
                'median': np.median(bp_gen),
                'p5': np.percentile(bp_gen, 5),
                'p95': np.percentile(bp_gen, 95),
            },
            'cl_signatures': {
                'mean': np.mean(cl_gen),
                'std': np.std(cl_gen),
                'median': np.median(cl_gen),
                'p5': np.percentile(cl_gen, 5),
                'p95': np.percentile(cl_gen, 95),
            },
            'comparison': {
                't_statistic': t_stat,
                'p_value': p_value,
                'cohens_d': cohens_d,
                'significant': p_value < 0.05,
            }
        }

    return statistics


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='ZKP Credential Simulation for Academic Credentials'
    )
    parser.add_argument(
        '--scenario', '-s',
        choices=['s1', 's2', 's3'],
        help='Specific scenario to run (default: all)'
    )
    parser.add_argument(
        '--iterations', '-n',
        type=int,
        default=1000,
        help='Number of iterations (default: 1000)'
    )
    parser.add_argument(
        '--warmup', '-w',
        type=int,
        default=100,
        help='Warmup iterations (default: 100)'
    )
    parser.add_argument(
        '--output', '-o',
        type=str,
        default=None,
        help='Output directory for CSV files'
    )
    parser.add_argument(
        '--seed',
        type=int,
        default=42,
        help='Random seed (default: 42)'
    )
    parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='Suppress output'
    )
    parser.add_argument(
        '--summary',
        action='store_true',
        help='Print scenario summary and exit'
    )

    args = parser.parse_args()

    if args.summary:
        print(scenario_summary())
        return 0

    results = run_simulation(
        scenario=args.scenario,
        iterations=args.iterations,
        warmup=args.warmup,
        output_dir=args.output,
        seed=args.seed,
        verbose=not args.quiet
    )

    return 0


if __name__ == '__main__':
    sys.exit(main())
