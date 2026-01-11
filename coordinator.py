"""
Coordinator Agent: Orchestrates the entire data quality workflow.
This is the main entry point that manages profiling, diagnosis, and repair agents.
"""

import json
import os
from typing import Optional, Dict, Any
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from models import (
    ProfilingReport,
    RepairPlan,
    DataQualityConfig
)
from profiling_agent import ProfilingAgent
from repair_agent import RepairAgent, MockRepairAgent


class DataQualityCoordinator:
    """
    Main coordinator that orchestrates the multi-agent data quality workflow.
    
    Workflow:
    1. Profiling Agent: Analyze dataset and detect issues
    2. Diagnosis Agent: (Optional) Deep-dive into root causes
    3. Repair Agent: Generate fix strategies
    4. Monitoring Agent: (Future) Track quality over time
    """
    
    def __init__(
        self,
        anthropic_api_key: Optional[str] = None,
        use_mock_repair: bool = False
    ):
        """
        Initialize the coordinator with all sub-agents.
        
        Args:
            anthropic_api_key: API key for Claude (for repair agent)
            use_mock_repair: If True, use mock repair agent (no API calls)
        """
        self.profiling_agent = ProfilingAgent()
        
        if use_mock_repair:
            self.repair_agent = MockRepairAgent()
        else:
            self.repair_agent = RepairAgent(api_key=anthropic_api_key)
        
        self.config = None
    
    def analyze_dataset(
        self,
        file_path: str,
        generate_repairs: bool = True,
        config: Optional[DataQualityConfig] = None
    ) -> Dict[str, Any]:
        """
        Run complete data quality analysis workflow.
        
        Args:
            file_path: Path to dataset file
            generate_repairs: Whether to generate repair strategies
            config: Optional configuration for quality checks
            
        Returns:
            Dictionary with profiling report and optional repair plan
        """
        print(f"🔍 Starting analysis of: {file_path}")
        
        # Store config
        if config:
            self.config = config
        
        # Step 1: Profile the dataset
        print("📊 Running profiling agent...")
        profiling_report = self.profiling_agent.profile_dataset(file_path)
        
        print(f"✅ Profiling complete!")
        print(f"   Quality Score: {profiling_report.quality_score}%")
        print(f"   Issues Found: {len(profiling_report.issues)}")
        
        result = {
            "profiling_report": profiling_report,
            "status": "profiled"
        }
        
        # Check if quality meets threshold
        if self.config:
            if profiling_report.quality_score < self.config.min_quality_score:
                print(f"⚠️  Quality score below threshold ({self.config.min_quality_score}%)")
        
        # Step 2: Generate repair plan if requested
        if generate_repairs and len(profiling_report.issues) > 0:
            print("\n🔧 Running repair agent...")
            
            # Focus on critical/high issues if configured
            focus_severity = None
            if self.config and profiling_report.quality_score < 50:
                focus_severity = ["critical", "high"]
                print("   Focusing on critical and high severity issues...")
            
            repair_plan = self.repair_agent.generate_repair_plan(
                profiling_report,
                focus_on_severity=focus_severity
            )
            
            print(f"✅ Repair plan generated!")
            print(f"   Strategies: {len(repair_plan.strategies)}")
            print(f"   Estimated Time: {repair_plan.estimated_time_seconds}s")
            
            result["repair_plan"] = repair_plan
            result["status"] = "ready_for_repair"
        
        return result
    
    def execute_repair_plan(
        self,
        file_path: str,
        repair_plan: RepairPlan,
        dry_run: bool = True
    ) -> Dict[str, Any]:
        """
        Execute a repair plan on the dataset.
        
        Args:
            file_path: Path to dataset file
            repair_plan: RepairPlan to execute
            dry_run: If True, don't actually modify data (just validate)
            
        Returns:
            Dictionary with execution results
        """
        import pandas as pd
        
        print(f"🚀 Executing repair plan...")
        print(f"   Dry Run: {dry_run}")
        
        # Load data
        df = pd.read_csv(file_path)
        original_df = df.copy()
        
        executed_strategies = []
        
        # Execute strategies in order
        for strategy_idx in repair_plan.execution_order:
            strategy = repair_plan.strategies[strategy_idx]
            
            print(f"\n📝 Executing strategy {strategy_idx + 1}/{len(repair_plan.strategies)}")
            print(f"   Type: {strategy.strategy_type}")
            print(f"   Column: {strategy.affects_columns}")
            
            if not dry_run:
                try:
                    # Execute the repair code
                    # Note: In production, you'd want better sandboxing
                    exec_globals = {"df": df, "pd": pd}
                    exec(strategy.implementation_code, exec_globals)
                    df = exec_globals["df"]
                    
                    executed_strategies.append({
                        "strategy_id": strategy.issue_id,
                        "status": "success",
                        "rows_affected": strategy.affects_columns
                    })
                    
                    print("   ✅ Success")
                    
                except Exception as e:
                    print(f"   ❌ Failed: {str(e)}")
                    executed_strategies.append({
                        "strategy_id": strategy.issue_id,
                        "status": "failed",
                        "error": str(e)
                    })
            else:
                print("   ⏭️  Skipped (dry run)")
                executed_strategies.append({
                    "strategy_id": strategy.issue_id,
                    "status": "skipped_dry_run"
                })
        
        result = {
            "status": "completed" if not dry_run else "dry_run_completed",
            "strategies_executed": executed_strategies,
            "original_shape": original_df.shape,
            "final_shape": df.shape if not dry_run else None
        }
        
        # Save repaired data if not dry run
        if not dry_run:
            output_path = Path(file_path).stem + "_repaired.csv"
            df.to_csv(output_path, index=False)
            result["output_file"] = output_path
            print(f"\n💾 Saved repaired data to: {output_path}")
        
        return result
    
    def generate_report(
        self,
        profiling_report: ProfilingReport,
        repair_plan: Optional[RepairPlan] = None,
        output_format: str = "markdown"
    ) -> str:
        """
        Generate a human-readable report.
        
        Args:
            profiling_report: ProfilingReport to summarize
            repair_plan: Optional RepairPlan to include
            output_format: "markdown", "html", or "json"
            
        Returns:
            Formatted report string
        """
        if output_format == "json":
            report_dict = {
                "profiling": profiling_report.model_dump(),
                "repair_plan": repair_plan.model_dump() if repair_plan else None
            }
            return json.dumps(report_dict, indent=2, default=str)
        
        elif output_format == "markdown":
            md = f"""# Data Quality Report: {profiling_report.dataset_name}

## Summary
- **Quality Score**: {profiling_report.quality_score}% {'🟢' if profiling_report.quality_score >= 80 else '🟡' if profiling_report.quality_score >= 60 else '🔴'}
- **Total Rows**: {profiling_report.row_count:,}
- **Total Columns**: {profiling_report.column_count}
- **Analysis Date**: {profiling_report.timestamp.strftime('%Y-%m-%d %H:%M:%S')}

## Issues Detected ({len(profiling_report.issues)})

"""
            # Group issues by severity
            for severity in ["critical", "high", "medium", "low"]:
                severity_issues = [i for i in profiling_report.issues if i.severity == severity]
                if severity_issues:
                    icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🔵"}[severity]
                    md += f"\n### {icon} {severity.upper()} ({len(severity_issues)})\n\n"
                    
                    for issue in severity_issues:
                        md += f"""**{issue.column_name}** - {issue.issue_type.replace('_', ' ').title()}
- Affected: {issue.affected_rows:,} rows ({issue.percentage}%)
- {issue.description}

"""
            
            # Add repair plan if available
            if repair_plan:
                md += f"\n## Repair Plan\n\n"
                md += f"- **Strategies**: {len(repair_plan.strategies)}\n"
                md += f"- **Estimated Time**: {repair_plan.estimated_time_seconds}s\n"
                md += f"- **Rollback Available**: {'Yes' if repair_plan.rollback_available else 'No'}\n\n"
                
                for idx, strategy in enumerate(repair_plan.strategies, 1):
                    md += f"""### Strategy {idx}: {strategy.strategy_type.title()}
- **Confidence**: {strategy.confidence_score * 100:.0f}%
- **Affects**: {', '.join(strategy.affects_columns)}
- **Rationale**: {strategy.rationale}

"""
            
            return md
        
        else:  # HTML
            # Simple HTML generation (could be more sophisticated)
            html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Data Quality Report: {profiling_report.dataset_name}</title>
    <style>
        body {{ font-family: Arial, sans-serif; max-width: 1200px; margin: 0 auto; padding: 20px; }}
        .summary {{ background: #f0f0f0; padding: 20px; border-radius: 8px; }}
        .issue {{ border-left: 4px solid #ccc; padding: 10px; margin: 10px 0; }}
        .critical {{ border-color: #dc3545; }}
        .high {{ border-color: #fd7e14; }}
        .medium {{ border-color: #ffc107; }}
        .low {{ border-color: #0dcaf0; }}
    </style>
</head>
<body>
    <h1>Data Quality Report: {profiling_report.dataset_name}</h1>
    <div class="summary">
        <h2>Summary</h2>
        <p><strong>Quality Score:</strong> {profiling_report.quality_score}%</p>
        <p><strong>Total Rows:</strong> {profiling_report.row_count:,}</p>
        <p><strong>Issues Found:</strong> {len(profiling_report.issues)}</p>
    </div>
    <h2>Issues</h2>
"""
            for issue in profiling_report.issues:
                html += f"""
    <div class="issue {issue.severity}">
        <h3>{issue.column_name} - {issue.issue_type.replace('_', ' ').title()}</h3>
        <p><strong>Severity:</strong> {issue.severity.upper()}</p>
        <p><strong>Affected:</strong> {issue.affected_rows:,} rows ({issue.percentage}%)</p>
        <p>{issue.description}</p>
    </div>
"""
            html += "</body></html>"
            return html


def main():
    """Example usage of the coordinator."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Data Quality Analysis System")
    parser.add_argument("file", help="Path to data file")
    parser.add_argument("--generate-repairs", action="store_true", 
                       help="Generate repair strategies")
    parser.add_argument("--execute-repairs", action="store_true",
                       help="Execute repair plan (requires --generate-repairs)")
    parser.add_argument("--output", choices=["markdown", "html", "json"],
                       default="markdown", help="Report output format")
    parser.add_argument("--api-key", help="Anthropic API key (for real repair agent)")
    parser.add_argument("--mock", action="store_true",
                       help="Use mock repair agent (no API calls)")
    
    args = parser.parse_args()
    
    # Initialize coordinator
    coordinator = DataQualityCoordinator(
        anthropic_api_key=args.api_key,
        use_mock_repair=args.mock or not args.api_key
    )
    
    # Run analysis
    result = coordinator.analyze_dataset(
        args.file,
        generate_repairs=args.generate_repairs
    )
    
    # Generate and save report
    report_text = coordinator.generate_report(
        result["profiling_report"],
        result.get("repair_plan"),
        output_format=args.output
    )
    
    # Save report
    output_file = f"quality_report.{args.output}"
    with open(output_file, 'w') as f:
        f.write(report_text)
    
    print(f"\n📄 Report saved to: {output_file}")
    
    # Execute repairs if requested
    if args.execute_repairs and "repair_plan" in result:
        exec_result = coordinator.execute_repair_plan(
            args.file,
            result["repair_plan"],
            dry_run=False
        )
        print(f"\n✅ Repairs executed: {exec_result['status']}")


if __name__ == "__main__":
    # Simple test without CLI
    import pandas as pd
    
    # Create test data
    test_data = pd.DataFrame({
        'customer_id': [1, 2, 3, 4, 5, 5],  # Duplicate
        'email': ['a@test.com', None, None, 'd@test.com', 'e@test.com', 'f@test.com'],
        'amount': [100, 200, 150, 10000, 180, 220],  # Outlier
        'date': ['2024-01-01', '2024-01-02', 'invalid', '2024-01-04', '2024-01-05', '2024-01-06']
    })
    
    test_data.to_csv('test_dataset.csv', index=False)
    
    # Run coordinator
    coordinator = DataQualityCoordinator(use_mock_repair=True)
    result = coordinator.analyze_dataset('test_dataset.csv', generate_repairs=True)
    
    # Print report
    report = coordinator.generate_report(
        result["profiling_report"],
        result.get("repair_plan")
    )
    print(report)