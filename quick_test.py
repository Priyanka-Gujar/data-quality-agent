# quick_test.py
import pandas as pd
from coordinator import DataQualityCoordinator

print("Creating sample data...")

# Create sample dataset with intentional issues
data = pd.DataFrame({
    'customer_id': [1, 2, 3, 4, 5, 5, 7],  # Duplicate ID (5 appears twice)
    'customer_email': [
        'alice@test.com', 
        None,  # Missing
        None,  # Missing
        'david@test.com', 
        'eve@test.com',
        'frank@test.com',
        'grace@test.com'
    ],
    'order_amount': [100.0, 200.0, 150.0, 50000.0, 180.0, 220.0, 190.0],  # 50000 is outlier
    'order_date': [
        '2024-01-01', 
        '2024-01-02', 
        'invalid',  # Invalid date
        '2024-01-04',
        '2024-01-05',
        '2024-01-06',
        '2024-01-07'
    ],
    'quantity': [10, 20, -5, 15, 25, 30, 18]  # -5 is negative (invalid)
})

# Save to CSV
data.to_csv('sample_sales.csv', index=False)
print("✓ Created sample_sales.csv")

print("\n" + "="*60)
print("RUNNING DATA QUALITY ANALYSIS")
print("="*60)

# Initialize coordinator (using mock mode - no API key needed)
coordinator = DataQualityCoordinator(use_mock_repair=True)

# Run analysis
result = coordinator.analyze_dataset(
    'sample_sales.csv',
    generate_repairs=True
)

# Print results
report = result['profiling_report']
print(f"\n📊 PROFILING RESULTS:")
print(f"   Dataset: {report.dataset_name}")
print(f"   Rows: {report.row_count:,}")
print(f"   Columns: {report.column_count}")
print(f"   Quality Score: {report.quality_score}%")
print(f"   Issues Found: {len(report.issues)}")

print(f"\n🔍 DETECTED ISSUES:")
for i, issue in enumerate(report.issues, 1):
    print(f"\n   {i}. {issue.column_name} - {issue.issue_type}")
    print(f"      Severity: {issue.severity.upper()}")
    print(f"      Affected: {issue.affected_rows} rows ({issue.percentage}%)")
    print(f"      Details: {issue.description}")

if 'repair_plan' in result:
    plan = result['repair_plan']
    print(f"\n🔧 REPAIR PLAN:")
    print(f"   Strategies: {len(plan.strategies)}")
    print(f"   Estimated Time: {plan.estimated_time_seconds}s")
    
    for i, strategy in enumerate(plan.strategies, 1):
        print(f"\n   Strategy {i}: {strategy.strategy_type}")
        print(f"      Confidence: {strategy.confidence_score * 100:.0f}%")
        print(f"      Rationale: {strategy.rationale[:100]}...")

# Generate markdown report
print("\n📄 Generating report...")
report_text = coordinator.generate_report(
    result['profiling_report'],
    result.get('repair_plan'),
    output_format='markdown'
)

with open('quality_report.md', 'w') as f:
    f.write(report_text)

print("✓ Saved quality_report.md")

print("\n" + "="*60)
print("✅ TEST COMPLETE!")
print("="*60)
print("\nFiles created:")
print("  - sample_sales.csv (test data)")
print("  - quality_report.md (analysis report)")
