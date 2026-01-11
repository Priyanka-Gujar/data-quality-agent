# 🔍 Agentic Data Quality Monitoring & Repair System

An intelligent, multi-agent system for automated data quality analysis, issue detection, and repair strategy generation. Built with Claude API, Pydantic, and production-ready Python.

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## 🎯 Overview

This system uses **specialized AI agents** to automate the tedious work of data quality management:

- **Profiling Agent**: Analyzes datasets using statistical methods to detect anomalies, missing values, outliers, type mismatches, and duplicates
- **Repair Agent**: Uses Claude API to generate context-aware, production-ready Python code for fixing issues
- **Coordinator Agent**: Orchestrates the multi-step workflow from analysis to repair execution
- **Monitoring Agent** (Future): Tracks quality metrics over time and alerts on degradation

### Why This Project Stands Out

1. **Real Agentic Architecture**: Multiple specialized agents working together, not just a wrapper around an LLM
2. **Structured Outputs**: Extensive use of Pydantic models for type safety and validation
3. **Production-Ready**: Generates actual executable code, not placeholder suggestions
4. **Domain Expertise**: Combines classical ML (statistical analysis) with modern GenAI (LLM-powered reasoning)
5. **End-to-End Pipeline**: From raw data to repaired dataset with comprehensive audit trail

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Coordinator Agent                        │
│                 (Orchestrates Workflow)                     │
└────────────┬──────────────┬─────────────┬───────────────────┘
             │              │             │
             ▼              ▼             ▼
    ┌────────────┐  ┌──────────────┐  ┌──────────────┐
    │ Profiling  │  │  Diagnosis   │  │    Repair    │
    │   Agent    │  │    Agent     │  │    Agent     │
    │            │  │  (Optional)  │  │  (LLM-based) │
    └─────┬──────┘  └──────┬───────┘  └──────┬───────┘
          │                │                 │
          │                ▼                 │
          │         ┌─────────────┐          │
          └────────►│   Pydantic  │◄─────────┘
                    │   Models    │
                    │  (Schemas)  │
                    └──────┬──────┘
                           │
                           ▼
                  ┌─────────────────┐
                  │  Data Storage   │
                  │  • PostgreSQL   │
                  │  • MLflow       │
                  │  • Time-series  │
                  └─────────────────┘
```

---

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/Priyanka-Gujar/data-quality-agent.git
cd data-quality-agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 🎯 Quick Test (No API Key Required!)

Run the demo to see the system in action:

```bash
python quick_test.py
```

This will:
- Create sample data with quality issues
- Run the profiling agent
- Generate repair strategies (using mock mode)
- Create a quality report

**All without needing an API key!** ✨

---

### Basic Usage

#### Option 1: Mock Mode (Recommended for Testing)

```python
from coordinator import DataQualityCoordinator

# Initialize with mock mode (no API key needed)
coordinator = DataQualityCoordinator(use_mock_repair=True)

# Analyze dataset
result = coordinator.analyze_dataset(
    file_path="data/sales_data.csv",
    generate_repairs=True
)

# Access results
profiling_report = result["profiling_report"]
repair_plan = result["repair_plan"]

print(f"Quality Score: {profiling_report.quality_score}%")
print(f"Issues Found: {len(profiling_report.issues)}")
print(f"Repair Strategies: {len(repair_plan.strategies)}")
```

#### Option 2: Real Claude API (Optional)

**First, set up your API key:**

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env and add your Anthropic API key
# Get your key from: https://console.anthropic.com/
```

Your `.env` file should look like:

```bash
ANTHROPIC_API_KEY=sk-ant-api03-your-actual-key-here
```

**Then use the coordinator:**

```python
from coordinator import DataQualityCoordinator

# The API key is automatically loaded from .env
coordinator = DataQualityCoordinator(use_mock_repair=False)

# Analyze dataset with real LLM-generated repairs
result = coordinator.analyze_dataset(
    file_path="data/sales_data.csv",
    generate_repairs=True
)
```

---

### Command-Line Interface

```bash
# Quick test with sample data
python quick_test.py

# Analyze your own dataset (mock mode - free!)
python coordinator.py data/your_file.csv --generate-repairs --mock

# Analyze with real API (requires API key in .env)
python coordinator.py data/your_file.csv --generate-repairs --output markdown

# Execute repairs with dry-run first (recommended)
python coordinator.py data/your_file.csv --generate-repairs --execute-repairs
```

---

### 🔐 API Key Setup (Optional)

**You don't need an API key to use this project!** Mock mode provides full functionality for testing and demonstration.

If you want to use real Claude API for production-grade repair strategies:

1. **Get an API key:**
   - Go to https://console.anthropic.com/
   - Sign up or log in
   - Navigate to API Keys section
   - Create a new key

2. **Set up environment variable:**
   ```bash
   # Copy the template
   cp .env.example .env
   
   # Edit .env and add your key
   ANTHROPIC_API_KEY=sk-ant-api03-your-key-here
   ```

3. **The `.env` file is in `.gitignore`** - your API key will never be committed to GitHub

4. **Use real API mode:**
   ```python
   coordinator = DataQualityCoordinator(use_mock_repair=False)
   ```

**Note:** Mock mode generates simpler but functional repair strategies. Real API mode uses Claude's reasoning for more sophisticated, context-aware repairs.

---

## 📊 Example Output

### Profiling Report

```
📊 Running profiling agent...
✅ Profiling complete!
   Quality Score: 67.5%
   Issues Found: 4

Issues Detected:
🔴 CRITICAL (1):
  • order_date - Type Mismatch
    Affected: 320 rows (3.2%)
    Invalid date formats detected

🟠 HIGH (1):
  • customer_email - Missing Values
    Affected: 1,250 rows (12.5%)
    Preventing customer communication

🟡 MEDIUM (2):
  • order_amount - Outliers
    Affected: 45 rows (0.45%)
    Values >3 std devs from mean
```

### Repair Strategy Example

```python
# Strategy: Imputation for missing emails
{
  "strategy_type": "imputation",
  "confidence_score": 0.85,
  "implementation_code": """
import pandas as pd

def repair_missing_emails(df):
    # For B2B customers, use company domain
    mask = df['customer_email'].isnull() & df['customer_type'].eq('B2B')
    df.loc[mask, 'customer_email'] = (
        df.loc[mask, 'customer_name']
        .str.lower()
        .str.replace(' ', '.')
        + '@' + df.loc[mask, 'company_domain']
    )
    
    # Flag B2C for manual follow-up
    mask_b2c = df['customer_email'].isnull() & df['customer_type'].eq('B2C')
    df.loc[mask_b2c, 'email_status'] = 'NEEDS_COLLECTION'
    
    return df
  """,
  "expected_impact": "Recovers ~60% of missing emails, flags rest for manual collection",
  "rationale": "B2B emails can be reconstructed from company domains"
}
```

---

## 🎯 What's the Difference Between Mock and Real API?

| Feature | Mock Mode | Real API Mode |
|---------|-----------|---------------|
| **Cost** | Free | ~$0.01-0.05 per analysis |
| **Speed** | Instant | 2-5 seconds per strategy |
| **API Key** | Not needed | Required |
| **Repair Quality** | Good (templated) | Excellent (context-aware) |
| **Use Case** | Testing, demos, learning | Production, complex data |


---

## 🔧 Components

### 1. Pydantic Models (`models.py`)

Type-safe data structures for the entire system:

```python
class DataQualityIssue(BaseModel):
    column_name: str
    issue_type: Literal["missing_values", "outliers", "type_mismatch", ...]
    severity: Literal["critical", "high", "medium", "low"]
    affected_rows: int
    percentage: float
    description: str

class RepairStrategy(BaseModel):
    strategy_type: Literal["imputation", "removal", "transformation", ...]
    implementation_code: str  # Production-ready Python
    confidence_score: float
    rationale: str
```

**Key Features:**
- Field validation with constraints
- Automatic type checking
- JSON serialization
- Custom validators

### 2. Profiling Agent (`profiling_agent.py`)

Statistical analysis and rule-based detection:

```python
class ProfilingAgent:
    def profile_dataset(self, file_path: str) -> ProfilingReport:
        # Load and analyze data
        # Detect: missing values, outliers, type issues, duplicates
        # Calculate quality score
        # Generate column profiles
```

**Detection Algorithms:**
- Missing values: Threshold-based (configurable)
- Outliers: Z-score (3σ default)
- Type mismatches: Parsing validation
- Duplicates: Hash-based detection
- Invalid values: Domain-specific rules

### 3. Repair Agent (`repair_agent.py`)

LLM-powered strategy generation:

```python
class RepairAgent:
    def generate_repair_plan(
        self, 
        report: ProfilingReport
    ) -> RepairPlan:
        # For each issue:
        #   1. Build context (stats, samples, metadata)
        #   2. Generate prompt for Claude
        #   3. Parse structured JSON response
        #   4. Create RepairStrategy object
        # Determine execution order
        # Return complete plan
```

**LLM Integration:**
- Uses Claude Sonnet 4 for reasoning
- Structured JSON outputs (validated with Pydantic)
- Context-aware code generation
- Confidence scoring

### 4. Coordinator (`coordinator.py`)

Workflow orchestration:

```python
class DataQualityCoordinator:
    def analyze_dataset(self, file_path: str) -> Dict:
        # Step 1: Profile data
        # Step 2: Generate repairs
        # Step 3: (Optional) Execute repairs
        # Step 4: Generate reports
```

---

## 📁 Project Structure

```
data-quality-agent/
├── models.py                 # Pydantic schemas (10+ models)
├── profiling_agent.py        # Statistical analysis agent
├── repair_agent.py           # LLM-powered repair agent
├── coordinator.py            # Main orchestration logic
├── requirements.txt          # Python dependencies
├── README.md                 # This file
├── SETUP_GUIDE.md            # Detailed setup instructions
├── ARCHITECTURE.md           # Technical architecture doc
├── .env.example              # Environment variable template
├── .gitignore                # Git ignore rules
├── tests/
│   ├── __init__.py
│   └── test_integration.py   # Comprehensive test suite
├── verify_setup.py           # Installation verification
└── quick_test.py             # Quick demo script
```

---

## 🎓 Technical Highlights

### 1. Multi-Agent Design Pattern

Each agent has a specific responsibility:
- **Profiling**: Statistical analysis (no LLM needed)
- **Repair**: Complex reasoning (LLM-powered)
- **Coordinator**: Workflow management

Using LLMs and classical ML where appropriate.

### 2. Pydantic for Type Safety

Every data structure is validated:

```python
@field_validator('quality_score')
@classmethod
def validate_quality_score(cls, v: float) -> float:
    return round(v, 2)
```

### 3. Production-Ready Code Generation

Generated repairs include:
- Error handling
- Edge case management
- Logging
- Documentation

### 4. Extensible Architecture

Easy to add new agents:

```python
class CustomValidationAgent:
    def validate_business_rules(self, df: pd.DataFrame) -> List[Issue]:
        # Custom logic here
        pass
```

---

## 🧪 Testing

```bash
# Run all tests
pytest tests/test_integration.py -v

# Run with coverage
pytest --cov=. tests/

# Run specific test
pytest tests/test_integration.py::TestProfilingAgent -v
```

### Test Results

![Test Results](pytest_results.png)

*All 23 tests passing with comprehensive coverage across profiling, repair, and coordination agents.*

### Test Coverage Areas
- ✅ Profiling agent detection accuracy
- ✅ Pydantic model validation
- ✅ Repair strategy generation
- ✅ End-to-end workflow
- ✅ Edge cases (empty data, single column, etc.)

---

## 🎯 Use Cases

### 1. Data Engineering Pipelines

Integrate into Airflow DAGs for automated quality checks:

```python
@dag(schedule_interval='@daily')
def data_quality_pipeline():
    @task
    def check_quality(file_path):
        coordinator = DataQualityCoordinator()
        return coordinator.analyze_dataset(file_path)
```

### 2. ML Pipeline Validation

Pre-training data validation:

```python
# Before training
result = coordinator.analyze_dataset('training_data.csv')
if result['profiling_report'].quality_score < 80:
    # Apply repairs or alert team
    pass
```

### 3. Data Lake Monitoring

Schedule quality checks on cloud storage:

```python
for file in s3_bucket.objects.filter(Prefix='raw/'):
    report = coordinator.analyze_dataset(file.key)
    log_metrics(report)
```

---

## 🔮 Future Enhancements

### Monitoring Agent
- Time-series quality tracking
- Anomaly detection in quality trends
- Alert system for quality degradation

### Diagnosis Agent
- Root cause analysis
- Impact assessment
- Cross-table consistency checks

### Advanced Features
- Distributed processing (Spark integration)
- Real-time streaming quality checks
- ML-based anomaly detection
- Custom rule engine
- API endpoints (FastAPI)
- Web UI (Streamlit/React)

---

## 📚 Technical Stack

- **Python 3.8+**: Core language
- **Pandas**: Data manipulation
- **Pydantic**: Data validation
- **Anthropic Claude**: LLM for repair strategies
- **NumPy/SciPy**: Statistical analysis
- **Pytest**: Testing framework
- **Great Expectations** (Future): Advanced validation
- **MLflow** (Future): Experiment tracking
- **FastAPI** (Future): REST API

---

## 🤝 Contributing

Contributions welcome! Areas of interest:
1. New detection algorithms
2. Additional repair strategies
3. Performance optimizations
4. Documentation improvements
5. Test coverage expansion

---

## 📄 License

MIT License - see LICENSE file for details

---

## 👤 Author

**Your Name**
- LinkedIn: [priyankagujarprofile](https://linkedin.com/in/priyankagujarprofile)
- GitHub: [@Priyanka-Gujar](https://github.com/Priyanka-Gujar)

---

## 🙏 Acknowledgments

- Inspired by production data quality challenges
- Built with [Anthropic Claude API](https://www.anthropic.com)
- Pydantic documentation and community

---

**⭐ If this project helps you, please star it on GitHub!**