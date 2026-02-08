# ZKP Credential Simulation

Simulation code and data for the paper:

**"Selective Disclosure for Academic Credentials on Permissioned Blockchains: A Comparative Analysis of Hyperledger Fabric with Bulletproofs versus Hyperledger Indy"**

*Submitted to IET Blockchain (2026)*

## Overview

This repository contains simulation models and benchmark data for comparing two zero-knowledge proof approaches for privacy-preserving academic credentials:

1. **Hyperledger Fabric + Bulletproofs**: Range proofs based on Pedersen commitments
2. **Hyperledger Indy + CL Signatures**: Camenisch-Lysyanskaya anonymous credentials

## Repository Structure

```
zkp-credential-simulation/
├── README.md                    # This file
├── LICENSE                      # MIT License
├── requirements.txt             # Python dependencies
├── config/
│   └── parameters.json          # Simulation parameters (Table 4.4)
├── src/
│   ├── __init__.py
│   ├── bulletproofs_model.py    # Bulletproofs simulation model
│   ├── cl_signatures_model.py   # CL Signatures simulation model
│   ├── scenarios.py             # S1, S2, S3 scenario definitions
│   └── runner.py                # Main simulation runner
├── notebooks/
│   ├── analysis.ipynb           # Statistical analysis
│   └── visualization.ipynb      # Figure generation
├── data/
│   ├── s1_results.csv           # Scenario 1: Degree Proof
│   ├── s2_results.csv           # Scenario 2: GPA Threshold
│   └── s3_results.csv           # Scenario 3: Date Range
└── tests/
    └── test_models.py           # Unit tests
```

## Scenarios

| Scenario | Description | Revealed | Hidden |
|----------|-------------|----------|--------|
| **S1: Degree Proof** | Prove valid degree from university | university, degree_type | GPA, date, ID |
| **S2: GPA Threshold** | Prove GPA >= 3.0 | Nothing | Exact GPA |
| **S3: Date Range** | Prove graduation 2020-2024 | Nothing | Exact date |

## Installation

```bash
# Clone the repository
git clone https://github.com/tuncersefa/zkp-credential-simulation.git
cd zkp-credential-simulation

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Run Simulation

```bash
# Run all scenarios
python -m src.runner

# Run specific scenario
python -m src.runner --scenario s1

# Run with custom iterations
python -m src.runner --iterations 500
```

### Reproduce Paper Results

```bash
# Generate benchmark data (1000 iterations per scenario)
python -m src.runner --iterations 1000 --output data/

# Run statistical analysis
jupyter notebook notebooks/analysis.ipynb

# Generate figures
jupyter notebook notebooks/visualization.ipynb
```

## Results Summary

### Proof Generation Time (ms)

| Scenario | Fabric + Bulletproofs | Indy + CL Signatures |
|----------|----------------------|---------------------|
| S1 (Degree) | 467 | 2134 |
| S2 (GPA) | 634 | 2567 |
| S3 (Date) | 798 | 2956 |

### Proof Size (bytes)

| Scenario | Fabric + Bulletproofs | Indy + CL Signatures |
|----------|----------------------|---------------------|
| S1 | 1229 | 587 |
| S2 | 1638 | 634 |
| S3 | 1946 | 712 |

## Parameters

Simulation parameters are defined in `config/parameters.json` and match Table 4.4 of the paper:

```json
{
  "bulletproofs": {
    "base_generation_ms": 0.25,
    "per_64bit_range_ms": 0.30,
    "per_attribute_ms": 0.02
  },
  "cl_signatures": {
    "base_generation_ms": 0.35,
    "per_attribute_ms": 0.08,
    "per_predicate_ms": 0.12
  }
}
```

## Academic Credential Schema

```json
{
  "schema_name": "AcademicDegree",
  "attributes": [
    "holder_did",
    "university_name",
    "degree_type",
    "field_of_study",
    "gpa",
    "graduation_date",
    "student_id"
  ]
}
```

## Citation

If you use this code or data, please cite:

```bibtex
@article{tuncer2026selective,
  title={Selective Disclosure for Academic Credentials on Permissioned Blockchains:
         A Comparative Analysis of Hyperledger Fabric with Bulletproofs versus Hyperledger Indy},
  author={Tuncer, Sefa and [Co-authors]},
  journal={IET Blockchain},
  year={2026}
}
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Contact

- **Author**: Sefa Tuncer
- **Email**: [Corresponding author email]
- **Institution**: [University/Institution]

## Acknowledgments

This research was conducted using a Kubernetes cluster with Hyperledger Fabric 2.5.x and Hyperledger Indy deployments. Benchmark data is based on actual production tests.
