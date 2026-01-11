🚀 Complete Setup Guide
This guide will walk you through setting up the Agentic Data Quality System from scratch.

📋 Prerequisites
System Requirements
Python 3.8 or higher
4GB+ RAM (8GB recommended for large datasets)
1GB disk space
Required Accounts
Anthropic API (optional - can use mock mode)
Sign up at: https://console.anthropic.com/
Get API key from dashboard
🔧 Installation
Step 1: Clone the Repository
bash
# Using HTTPS
git clone https://github.com/yourusername/data-quality-agent.git

# OR using SSH
git clone git@github.com:yourusername/data-quality-agent.git

cd data-quality-agent
Step 2: Create Virtual Environment
Using venv (recommended):

bash
# Create virtual environment
python -m venv venv

# Activate it
# On macOS/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
Using conda:

bash
conda create -n data-quality python=3.10
conda activate data-quality
Step 3: Install Dependencies
bash
# Install all requirements
pip install -r requirements.txt

# OR install minimal version (no dev tools)
pip install pandas numpy pydantic anthropic openpyxl pyarrow
Step 4: Configure Environment
Create a .env file in the project root:

bash
# .env file
ANTHROPIC_API_KEY=your_api_key_here  # Optional - can use mock mode

# Optional configurations
DATA_QUALITY_THRESHOLD=70.0
MAX_FILE_SIZE_MB=100
LOG_LEVEL=INFO
✅ Verify Installation
Run the verification script:

python
# verify_setup.py
import sys
print(f"Python version: {sys.version}")

try:
    import pandas as pd
    print(f"✓ Pandas {pd.__version__}")
except ImportError:
    print("✗ Pandas not installed")

try:
    import pydantic
    print(f"✓ Pydantic {pydantic.__version__}")
except ImportError:
    print("✗ Pydantic not installed")

try:
    import anthropic
    print(f"✓ Anthropic {anthropic.__version__}")
except ImportError:
    print("✗ Anthropic not installed")

print("\n✓ All core dependencies installed!")
Run it:

bash
python verify_setup.py
🎯 Quick Test
Create Sample Data
python
# create_sample_data.py
import pandas as pd

# Create dataset with intentional quality issues
data = pd.DataFrame({
    'customer_id': [1, 2, 3, 4, 5, 5, 7],  # Duplicate ID
    'customer_email': ['a@test.com', None, None, 'd@test.com', 'e@test.com', 'f@test.com', 'g@test.com'],
    'order_amount': [100.0, 200.0, 150.0, 50000.0, 180.0, 220.0, 190.0],  # Outlier
    'order_date': ['2024-01-01', '2024-01-02', 'invalid', '2024-01-04', '2024-01-05', '2024-01-06', '2024-01-07'],
    'quantity': [10, 20, -5, 15, 25, 30, 18]  # Negative value
})

data.to_csv('sample_sales.csv', index=False)
print("✓ Created sample_sales.csv")
Run First Analysis
python
# test_analysis.py
from coordinator import DataQualityCoordinator

# Initialize with mock mode (no API key needed)
coordinator = DataQualityCoordinator(use_mock_repair=True)

# Run analysis
result = coordinator.analyze_dataset(
    'sample_sales.csv',
    generate_repairs=True
)

# Print results
print(f"\nQuality Score: {result['profiling_report'].quality_score}%")
print(f"Issues Found: {len(result['profiling_report'].issues)}")
print(f"Repair Strategies: {len(result['repair_plan'].strategies)}")

# Generate report
report = coordinator.generate_report(
    result['profiling_report'],
    result['repair_plan'],
    output_format='markdown'
)

with open('quality_report.md', 'w') as f:
    f.write(report)

print("\n✓ Report saved to quality_report.md")
Run it:

bash
python create_sample_data.py
python test_analysis.py
🔑 API Key Setup (Optional)
Get Anthropic API Key
Go to https://console.anthropic.com/
Sign up or log in
Navigate to API Keys section
Create new key
Copy the key (starts with sk-ant-...)
Configure API Key
Option 1: Environment Variable

bash
export ANTHROPIC_API_KEY="sk-ant-api03-..."
Option 2: .env File

bash
echo 'ANTHROPIC_API_KEY=sk-ant-api03-...' > .env
Option 3: Pass Directly

python
coordinator = DataQualityCoordinator(
    anthropic_api_key="sk-ant-api03-..."
)
🧪 Run Tests
bash
# Install test dependencies
pip install pytest pytest-cov

# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_profiling.py -v

# Run specific test
pytest tests/test_integration.py::TestProfilingAgent::test_detect_missing_values -v
📊 Usage Examples
Example 1: Basic Analysis
python
from coordinator import DataQualityCoordinator

coordinator = DataQualityCoordinator(use_mock_repair=True)
result = coordinator.analyze_dataset('your_data.csv')

report = result['profiling_report']
print(f"Quality: {report.quality_score}%")
for issue in report.issues:
    print(f"- {issue.column_name}: {issue.issue_type}")
Example 2: With API Key
python
import os
from coordinator import DataQualityCoordinator

api_key = os.getenv('ANTHROPIC_API_KEY')
coordinator = DataQualityCoordinator(
    anthropic_api_key=api_key,
    use_mock_repair=False
)

result = coordinator.analyze_dataset(
    'data.csv',
    generate_repairs=True
)

# Real LLM-generated repair strategies!
for strategy in result['repair_plan'].strategies:
    print(f"\n{strategy.strategy_type}:")
    print(strategy.rationale)
Example 3: Custom Configuration
python
from coordinator import DataQualityCoordinator
from models import DataQualityConfig, ValidationRule

# Define custom config
config = DataQualityConfig(
    dataset_name="sales_data",
    min_quality_score=80.0,
    max_missing_percentage=5.0,
    alert_on_schema_drift=True,
    validation_rules=[
        ValidationRule(
            rule_name="email_format",
            column_name="email",
            rule_type="regex",
            regex_pattern=r'^[\w\.-]+@[\w\.-]+\.\w+$',
            error_message="Invalid email format"
        )
    ]
)

coordinator = DataQualityCoordinator(use_mock_repair=True)
result = coordinator.analyze_dataset('data.csv', config=config)
Example 4: Execute Repairs
python
from coordinator import DataQualityCoordinator

coordinator = DataQualityCoordinator(use_mock_repair=True)

# Analyze
result = coordinator.analyze_dataset(
    'data.csv',
    generate_repairs=True
)

# Dry run first (recommended)
dry_run_result = coordinator.execute_repair_plan(
    'data.csv',
    result['repair_plan'],
    dry_run=True
)

print(f"Dry run: {dry_run_result['status']}")

# Execute for real
exec_result = coordinator.execute_repair_plan(
    'data.csv',
    result['repair_plan'],
    dry_run=False
)

print(f"Repaired data saved to: {exec_result['output_file']}")
🐛 Troubleshooting
Common Issues
Issue: ModuleNotFoundError

bash
# Solution: Ensure virtual environment is activated
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows

# Reinstall dependencies
pip install -r requirements.txt
Issue: API Key Error

bash
# Solution: Check API key is set
echo $ANTHROPIC_API_KEY

# OR use mock mode
coordinator = DataQualityCoordinator(use_mock_repair=True)
Issue: Memory Error on Large Files

python
# Solution: Use sampling
from profiling_agent import ProfilingAgent

agent = ProfilingAgent()
report = agent.profile_dataset('large_file.csv', sample_size=10000)
Issue: Tests Failing

bash
# Solution: Check Python version
python --version  # Should be 3.8+

# Update dependencies
pip install --upgrade -r requirements.txt
🚀 Next Steps
Read the full README: README.md
Try the examples: examples/demo_notebook.ipynb
Run on your data: Start with small files
Customize agents: Add your own detection logic
Deploy: Integrate into your data pipeline
📚 Additional Resources
Documentation: docs/ folder
API Reference: docs/api_reference.md
Architecture Deep Dive: docs/architecture.md
Contributing Guide: CONTRIBUTING.md
Changelog: CHANGELOG.md
🆘 Getting Help
GitHub Issues: https://github.com/yourusername/data-quality-agent/issues
Discussions: https://github.com/yourusername/data-quality-agent/discussions
Email: your.email@example.com
✨ Success Checklist
 Python 3.8+ installed
 Virtual environment created and activated
 All dependencies installed
 Sample data created
 First analysis successful
 Tests passing
 Report generated
 (Optional) API key configured
If all checked, you're ready to go! 🎉

