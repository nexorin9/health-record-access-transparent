# Health Record Access Transparency Tool

Provides patients with readable electronic health record access logs: which institutions accessed their electronic health card data, when, and for what reason.

## Features

- **Patient Perspective Log Query**: Query all health record access records by patient ID
- **Institution Statistics**: Statistics on health record access by medical institutions
- **Anomaly Detection**: Automatically identify abnormal access patterns (late-night access, high-frequency access, etc.)
- **Visual Reports**: CLI table display and HTML visual report support
- **Data Export**: CSV/JSON format export for further analysis
- **Configurable Rules**: Define and adjust detection rules via YAML files

## Technical Architecture

- Python 3.10+
- Pure Python implementation, no external database dependency
- CLI tool (using rich library for beautified output)
- Single-file HTML visualization (no web server required)

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Basic Commands

```bash
# View help
python -m src --help

# Query patient access records
python -m src --patient-id P001

# View overall summary
python -m src --summary

# View anomaly report
python -m src --anomaly

# Query institution statistics
python -m src --institution-id I001
```

### Output Formats

```bash
# Table output (default)
python -m src --summary

# JSON output
python -m src --summary --output-format json

# Specify output format
python -m src --patient-id P001 --output-format table
```

### Data Export

```bash
# Export complete report to directory (CSV/JSON format)
python -m src --export ./exports

# Export specified patient log
python -m src --export ./exports --patient-id P001

# Export HTML report
python -m src --export-html health_report.html
```

### Custom Data Path

```bash
# Specify data directory
python -m src --load-data /path/to/data --summary
```

### Run Demo Script

```bash
# Windows
scripts\run_demo.bat

# Or run directly
python scripts/demo_runner.py
```

## Command Line Parameters

| Parameter | Description |
|-----------|-------------|
| `--help` | Show help information |
| `--load-data PATH` | Specify data directory (default: src/data) |
| `--patient-id ID` | Query access records for specified patient ID |
| `--institution-id ID` | Query access statistics for specified institution |
| `--anomaly` | Execute anomaly detection and show report |
| `--summary` | Show overall statistics summary |
| `--output-format FORMAT` | Output format: table (default) / json / html |
| `--top-n N` | Display top N entries (default: 10) |
| `--export DIR` | Export report to specified directory (CSV/JSON format) |
| `--export-html FILE` | Export HTML report to specified file |

## Data Format

### Access Records CSV (access_records.csv)

| Field | Description | Example |
|-------|-------------|---------|
| record_id | Record ID | R001 |
| patient_id | Patient ID | P001 |
| card_number | Health Card Number | HC123456789 |
| institution_id | Institution ID | I001 |
| institution_name | Institution Name | Zhongshan Hospital Affiliated to Fudan University |
| access_type | Access Type | Read/Modify/Query |
| data_scope | Data Scope | First page of medical record/Lab report/Imaging report/Prescription etc. |
| timestamp | Access Time | 2024-01-08 09:07:44 |
| related_encounter_id | Encounter ID | ENC001 |
| remarks | Remarks | - |

### Institution Information CSV (institutions.csv)

| Field | Description | Example |
|-------|-------------|---------|
| institution_id | Institution ID | I001 |
| name | Institution Name | Zhongshan Hospital Affiliated to Fudan University |
| type | Institution Type | Tertiary Hospital/Primary Healthcare Institution/Specialty Hospital |
| region | Region | Shanghai |
| is_medical_alliance_member | Medical Alliance Member | true/false |

## Anomaly Detection Rules

### Built-in Rules

1. **Late Night Access Detection (LateNightAccessRule)**
   - Detection Time: 23:00 - 06:00
   - Severity: warn

2. **High Frequency Access Detection (HighFrequencyAccessRule)**
   - Single patient single day access threshold: default 10 times
   - Severity: warn

3. **Sensitive Department Cross-Region Detection (SensitiveDepartmentCrossRegionRule)**
   - Sensitive Departments: Psychiatry, Psychology, Infectious Disease, Venereal Disease, AIDS
   - Severity: warn

### Configurable Rules

Rules are defined via YAML files in the `rules/` directory:

```yaml
# rules/late_night.yaml
rule_type: late_night
name: Late Night Access Detection
enabled: true
parameters:
  start_hour: 23
  end_hour: 6
severity: warn
```

Rules can be loaded from YAML files via `DynamicRuleEngine`.

## Configuration

### Environment Variables

- `HAT_CONFIG_PATH`: Configuration file path

### Configuration File (config.yaml)

```yaml
# Anomaly detection rule configuration
anomaly_detection:
  # Late night time period
  late_night:
    start: 23
    end: 6

  # High frequency access threshold
  high_frequency_threshold: 10

  # Sensitive department list
  sensitive_departments:
    - Psychiatry
    - Psychology
    - Infectious Disease

  # Enable cross-region detection
  cross_region_check_enabled: true

# Data path configuration
data:
  path: src/data

# Export settings
export:
  default_output_dir: ./exports
  html_template_path: templates/access_dashboard.html

# Logging configuration
logging:
  level: INFO
```

## Project Structure

```
health-record-access-transparent/
├── src/
│   ├── __init__.py
│   ├── __main__.py           # CLI entry point
│   ├── config.py             # Configuration module
│   ├── rule_loader.py        # Rule loader
│   ├── models/               # Data models
│   │   ├── __init__.py
│   │   └── access_log_models.py
│   ├── loaders/              # Data loading
│   │   ├── __init__.py
│   │   └── csv_loader.py
│   ├── aggregator/           # Data aggregation
│   │   ├── __init__.py
│   │   ├── patient_aggregator.py
│   │   └── institution_aggregator.py
│   ├── anomaly/             # Anomaly detection
│   │   ├── __init__.py
│   │   ├── rule_engine.py
│   │   └── rules.py
│   ├── timeline/             # Timeline
│   │   └── __init__.py
│   ├── cli/                 # CLI module
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── rich_display.py
│   │   ├── export.py
│   │   └── html_exporter.py
│   └── data/                # Sample data
│       ├── __init__.py
│       └── sample_data_generator.py
├── scripts/
│   ├── demo_runner.py        # Demo script
│   └── run_demo.bat          # Windows batch
├── rules/                   # Configurable rules
│   ├── late_night.yaml
│   ├── sensitive_department.yaml
│   └── high_frequency.yaml
├── templates/
│   └── access_dashboard.html # HTML visualization template
├── requirements.txt          # Dependencies
├── config.yaml.example       # Configuration example
└── README.md
```

## FAQ

### Q: How to generate new simulated data?
```bash
cd src
python -c "from data.sample_data_generator import SampleDataGenerator; g = SampleDataGenerator(); g.generate_all()"
```

### Q: How to add a new anomaly detection rule?
Create a new YAML file in the `rules/` directory and define the rule type and parameters.

### Q: Can the HTML report be used offline?
Yes, the HTML report has all CSS and JS embedded with no external dependencies and can be opened directly in a browser.

---

## Support the Author

If you find this project helpful, feel free to support the author!
Wechat:gdgdmp

**Buy me a coffee (crypto)**

| Currency | Address |
|----------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |