"""
Repair Agent: Uses LLM to generate intelligent repair strategies for data quality issues.
This agent leverages Claude API to create context-aware, production-ready fix code.
"""

import json
from typing import List, Dict, Any
import anthropic

from models import (
    ProfilingReport,
    DataQualityIssue,
    RepairStrategy,
    RepairPlan
)


class RepairAgent:
    """
    LLM-powered agent that generates repair strategies for data quality issues.
    Uses Claude API with structured outputs (via JSON mode).
    """
    
    def __init__(self, api_key: str = None, model: str = "claude-sonnet-4-20250514"):
        """
        Initialize the repair agent.
        
        Args:
            api_key: Anthropic API key (will use env var ANTHROPIC_API_KEY if not provided)
            model: Claude model to use
        """
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
    
    def generate_repair_plan(
        self, 
        report: ProfilingReport,
        max_strategies: int = 10,
        focus_on_severity: List[str] = None
    ) -> RepairPlan:
        """
        Generate a comprehensive repair plan for all issues in a profiling report.
        
        Args:
            report: ProfilingReport from profiling agent
            max_strategies: Maximum number of repair strategies to generate
            focus_on_severity: Optional filter to focus on specific severities
            
        Returns:
            RepairPlan with multiple strategies and execution order
        """
        # Filter issues if needed
        issues_to_fix = report.issues
        if focus_on_severity:
            issues_to_fix = [
                issue for issue in issues_to_fix 
                if issue.severity in focus_on_severity
            ]
        
        # Limit number of issues
        issues_to_fix = issues_to_fix[:max_strategies]
        
        # Generate strategies for each issue
        strategies = []
        for issue in issues_to_fix:
            strategy = self._generate_strategy_for_issue(issue, report)
            if strategy:
                strategies.append(strategy)
        
        # Determine execution order based on dependencies
        execution_order = self._determine_execution_order(strategies)
        
        # Calculate total estimated time
        total_time = sum(
            s.estimated_runtime_seconds or 1.0 
            for s in strategies
        )
        
        return RepairPlan(
            report_id=f"{report.dataset_name}_{report.timestamp.isoformat()}",
            strategies=strategies,
            execution_order=execution_order,
            estimated_time_seconds=round(total_time, 2),
            rollback_available=True
        )
    
    def _generate_strategy_for_issue(
        self, 
        issue: DataQualityIssue,
        report: ProfilingReport
    ) -> RepairStrategy:
        """
        Generate a single repair strategy for a specific issue using Claude API.
        
        Args:
            issue: The data quality issue to address
            report: Full profiling report for context
            
        Returns:
            RepairStrategy with implementation code and metadata
        """
        # Build context for the LLM
        context = self._build_issue_context(issue, report)
        
        # Create prompt for Claude
        prompt = self._create_repair_prompt(issue, context)
        
        # Call Claude API
        response = self.client.messages.create(
            model=self.model,
            max_tokens=2000,
            temperature=0.3,  # Lower temperature for more consistent code
            messages=[{
                "role": "user",
                "content": prompt
            }]
        )
        
        # Parse response
        response_text = response.content[0].text
        
        # Extract JSON from response (handle markdown code blocks)
        json_str = self._extract_json(response_text)
        strategy_data = json.loads(json_str)
        
        # Create RepairStrategy object
        return RepairStrategy(
            issue_id=f"{issue.column_name}_{issue.issue_type}",
            strategy_type=strategy_data['strategy_type'],
            implementation_code=strategy_data['implementation_code'],
            expected_impact=strategy_data['expected_impact'],
            confidence_score=float(strategy_data['confidence_score']),
            rationale=strategy_data['rationale'],
            estimated_runtime_seconds=strategy_data.get('estimated_runtime_seconds', 1.0),
            affects_columns=[issue.column_name],
            creates_new_columns=strategy_data.get('creates_new_columns', [])
        )
    
    def _build_issue_context(
        self, 
        issue: DataQualityIssue, 
        report: ProfilingReport
    ) -> Dict[str, Any]:
        """Build contextual information about the issue for the LLM."""
        # Get column profile for the affected column
        column_profile = None
        for profile in report.column_profiles:
            if profile.column_name == issue.column_name:
                column_profile = profile
                break
        
        context = {
            "dataset_name": report.dataset_name,
            "total_rows": report.row_count,
            "column_name": issue.column_name,
            "issue_type": issue.issue_type,
            "severity": issue.severity,
            "affected_rows": issue.affected_rows,
            "percentage": issue.percentage,
            "description": issue.description
        }
        
        if column_profile:
            context.update({
                "data_type": column_profile.data_type,
                "null_count": column_profile.null_count,
                "unique_count": column_profile.unique_count,
                "top_values": column_profile.top_values
            })
            
            if column_profile.mean is not None:
                context.update({
                    "mean": column_profile.mean,
                    "median": column_profile.median,
                    "std_dev": column_profile.std_dev,
                    "min_value": column_profile.min_value,
                    "max_value": column_profile.max_value
                })
        
        if issue.sample_values:
            context["sample_problematic_values"] = issue.sample_values[:5]
        
        return context
    
    def _create_repair_prompt(
        self, 
        issue: DataQualityIssue, 
        context: Dict[str, Any]
    ) -> str:
        """Create a detailed prompt for Claude to generate repair strategy."""
        
        prompt = f"""You are a data quality repair expert. Generate a production-ready repair strategy for the following data quality issue.

ISSUE DETAILS:
{json.dumps(context, indent=2)}

REQUIREMENTS:
1. Choose the most appropriate strategy_type from: ["imputation", "removal", "transformation", "validation", "deduplication"]
2. Generate working Python code using pandas that can be directly executed
3. The code should be defensive (handle edge cases, check for null values)
4. Include comments explaining the approach
5. Provide realistic confidence_score (0.0 to 1.0) based on complexity and risk
6. Explain the rationale for your chosen approach
7. Estimate runtime in seconds for a dataset of {context['total_rows']} rows

RESPONSE FORMAT:
Return ONLY a valid JSON object (no markdown, no code blocks) with this exact structure:
{{
    "strategy_type": "one of: imputation|removal|transformation|validation|deduplication",
    "implementation_code": "complete Python code using pandas",
    "expected_impact": "description of what this will accomplish",
    "confidence_score": 0.85,
    "rationale": "explanation of why this approach was chosen",
    "estimated_runtime_seconds": 2.5,
    "creates_new_columns": ["list", "of", "new", "columns"]
}}

IMPORTANT GUIDELINES:
- For missing_values: Consider imputation (mean/median/mode/forward-fill) or flagging
- For outliers: Consider capping, transformation, or flagging for review
- For type_mismatch: Consider robust parsing with fallback logic
- For duplicates: Consider deduplication with tie-breaking rules
- For invalid_values: Consider validation and correction rules

Generate the repair strategy now:"""
        
        return prompt
    
    def _extract_json(self, text: str) -> str:
        """Extract JSON from LLM response, handling markdown code blocks."""
        text = text.strip()
        
        # Remove markdown code blocks if present
        if text.startswith('```json'):
            text = text[7:]  # Remove ```json
        elif text.startswith('```'):
            text = text[3:]  # Remove ```
        
        if text.endswith('```'):
            text = text[:-3]  # Remove closing ```
        
        return text.strip()
    
    def _determine_execution_order(
        self, 
        strategies: List[RepairStrategy]
    ) -> List[int]:
        """
        Determine optimal execution order for strategies.
        
        Rules:
        1. Type transformations should happen first
        2. Imputations should happen before validations
        3. Deduplication should happen last
        
        Returns:
            List of strategy indices in execution order
        """
        # Priority mapping
        priority_map = {
            "transformation": 1,
            "imputation": 2,
            "validation": 3,
            "removal": 4,
            "deduplication": 5
        }
        
        # Create list of (index, priority) tuples
        indexed_strategies = [
            (idx, priority_map.get(s.strategy_type, 99))
            for idx, s in enumerate(strategies)
        ]
        
        # Sort by priority
        indexed_strategies.sort(key=lambda x: x[1])
        
        # Return just the indices
        return [idx for idx, _ in indexed_strategies]


# Example usage (for testing without API key)
class MockRepairAgent(RepairAgent):
    """Mock version for testing without API key."""
    
    def __init__(self):
        # Don't call super().__init__() to avoid needing API key
        self.model = "mock"
    
    def _generate_strategy_for_issue(
        self, 
        issue: DataQualityIssue,
        report: ProfilingReport
    ) -> RepairStrategy:
        """Generate mock repair strategy based on issue type."""
        
        # Mock strategies based on issue type
        if issue.issue_type == "missing_values":
            return RepairStrategy(
                issue_id=f"{issue.column_name}_missing",
                strategy_type="imputation",
                implementation_code=f"""# Impute missing values in {issue.column_name}
import pandas as pd
import numpy as np

def impute_missing_{issue.column_name.replace('-', '_')}(df):
    # Calculate imputation value (median for numeric, mode for categorical)
    if pd.api.types.is_numeric_dtype(df['{issue.column_name}']):
        impute_value = df['{issue.column_name}'].median()
        df['{issue.column_name}_imputed'] = df['{issue.column_name}'].fillna(impute_value)
    else:
        impute_value = df['{issue.column_name}'].mode()[0]
        df['{issue.column_name}_imputed'] = df['{issue.column_name}'].fillna(impute_value)
    
    # Create flag for imputed values
    df['{issue.column_name}_was_imputed'] = df['{issue.column_name}'].isnull()
    
    return df

df = impute_missing_{issue.column_name.replace('-', '_')}(df)""",
                expected_impact=f"Fills {issue.affected_rows} missing values using statistical imputation",
                confidence_score=0.75,
                rationale=f"Statistical imputation is appropriate for {issue.percentage}% missing data. "
                         f"We create a flag column to track imputed values for transparency.",
                estimated_runtime_seconds=1.5,
                affects_columns=[issue.column_name],
                creates_new_columns=[f"{issue.column_name}_imputed", f"{issue.column_name}_was_imputed"]
            )
        
        elif issue.issue_type == "outliers":
            return RepairStrategy(
                issue_id=f"{issue.column_name}_outliers",
                strategy_type="validation",
                implementation_code=f"""# Flag outliers in {issue.column_name}
import pandas as pd
import numpy as np

def flag_outliers_{issue.column_name.replace('-', '_')}(df):
    # Calculate outlier thresholds
    mean = df['{issue.column_name}'].mean()
    std = df['{issue.column_name}'].std()
    threshold = 3 * std
    
    # Create outlier flag
    df['{issue.column_name}_is_outlier'] = np.abs(df['{issue.column_name}'] - mean) > threshold
    
    # Log outliers for manual review
    outliers = df[df['{issue.column_name}_is_outlier']]
    if len(outliers) > 0:
        outliers.to_csv('{issue.column_name}_outliers_review.csv', index=False)
    
    return df

df = flag_outliers_{issue.column_name.replace('-', '_')}(df)""",
                expected_impact=f"Flags {issue.affected_rows} outlier values for manual review",
                confidence_score=0.90,
                rationale="Flagging outliers preserves data while enabling review. "
                         "This is safer than automatic removal for business-critical data.",
                estimated_runtime_seconds=1.0,
                affects_columns=[issue.column_name],
                creates_new_columns=[f"{issue.column_name}_is_outlier"]
            )
        
        elif issue.issue_type == "type_mismatch":
            return RepairStrategy(
                issue_id=f"{issue.column_name}_type",
                strategy_type="transformation",
                implementation_code=f"""# Fix type mismatches in {issue.column_name}
import pandas as pd

def fix_types_{issue.column_name.replace('-', '_')}(df):
    # Attempt robust parsing
    def safe_parse(value):
        try:
            return pd.to_numeric(value)
        except:
            try:
                return pd.to_datetime(value)
            except:
                return value
    
    df['{issue.column_name}_parsed'] = df['{issue.column_name}'].apply(safe_parse)
    df['{issue.column_name}_parse_failed'] = (
        df['{issue.column_name}_parsed'].astype(str) == df['{issue.column_name}'].astype(str)
    )
    
    return df

df = fix_types_{issue.column_name.replace('-', '_')}(df)""",
                expected_impact=f"Parses {issue.affected_rows} values with flexible type conversion",
                confidence_score=0.80,
                rationale="Flexible parsing with multiple fallback strategies handles various formats. "
                         "Failed conversions are flagged for investigation.",
                estimated_runtime_seconds=2.0,
                affects_columns=[issue.column_name],
                creates_new_columns=[f"{issue.column_name}_parsed", f"{issue.column_name}_parse_failed"]
            )
        
        else:
            # Generic strategy
            return RepairStrategy(
                issue_id=f"{issue.column_name}_{issue.issue_type}",
                strategy_type="validation",
                implementation_code=f"# Validation strategy for {issue.column_name}\npass",
                expected_impact=f"Validates and flags issues in {issue.column_name}",
                confidence_score=0.70,
                rationale="Generic validation approach for unspecified issue type",
                estimated_runtime_seconds=1.0,
                affects_columns=[issue.column_name],
                creates_new_columns=[]
            )


if __name__ == "__main__":
    # Example: Generate repair plan for mock issues
    from profiling_agent import ProfilingAgent
    import pandas as pd
    
    # Create sample data
    sample_data = pd.DataFrame({
        'customer_email': [None, None, 'test@example.com', 'valid@test.com'],
        'order_amount': [100, 200, 50000, 150],  # Outlier
        'order_date': ['2024-01-01', '2024-01-02', 'invalid', '2024-01-04']
    })
    
    sample_data.to_csv('test_data.csv', index=False)
    
    # Profile the data
    profiler = ProfilingAgent()
    report = profiler.profile_dataset('test_data.csv')
    
    # Generate repair plan
    repair_agent = MockRepairAgent()  # Use mock for testing
    plan = repair_agent.generate_repair_plan(report)
    
    print(json.dumps(plan.model_dump(), indent=2, default=str))