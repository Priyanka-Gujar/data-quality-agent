"""
Profiling Agent: Analyzes datasets and detects data quality issues.
This agent is responsible for the first stage of the quality pipeline.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
from pathlib import Path
import json

from models import (
    ProfilingReport, 
    DataQualityIssue, 
    ColumnProfile
)


class ProfilingAgent:
    """
    Agent that profiles datasets and identifies data quality issues.
    Uses statistical analysis and rule-based detection.
    """
    
    def __init__(
        self,
        missing_threshold: float = 5.0,
        outlier_std_threshold: float = 3.0,
        duplicate_threshold: float = 1.0
    ):
        """
        Initialize the profiling agent.
        
        Args:
            missing_threshold: % of missing values to trigger an issue
            outlier_std_threshold: Standard deviations for outlier detection
            duplicate_threshold: % of duplicates to trigger an issue
        """
        self.missing_threshold = missing_threshold
        self.outlier_std_threshold = outlier_std_threshold
        self.duplicate_threshold = duplicate_threshold
    
    def profile_dataset(
        self, 
        file_path: str,
        sample_size: Optional[int] = None
    ) -> ProfilingReport:
        """
        Profile a dataset and generate a comprehensive quality report.
        
        Args:
            file_path: Path to the data file (CSV, Parquet, JSON, Excel)
            sample_size: Optional limit on rows to analyze
            
        Returns:
            ProfilingReport with detailed analysis and detected issues
        """
        # Load data
        df = self._load_data(file_path)
        
        if sample_size and len(df) > sample_size:
            df = df.sample(n=sample_size, random_state=42)
        
        # Generate column profiles
        column_profiles = [
            self._profile_column(df, col) for col in df.columns
        ]
        
        # Detect issues
        issues = []
        issues.extend(self._detect_missing_values(df))
        issues.extend(self._detect_outliers(df))
        issues.extend(self._detect_type_mismatches(df))
        issues.extend(self._detect_duplicates(df))
        issues.extend(self._detect_invalid_values(df))
        
        # Calculate overall quality score
        quality_score = self._calculate_quality_score(df, issues)
        
        # Calculate memory usage
        memory_mb = df.memory_usage(deep=True).sum() / (1024 * 1024)
        
        return ProfilingReport(
            dataset_name=Path(file_path).name,
            file_path=file_path,
            row_count=len(df),
            column_count=len(df.columns),
            memory_usage_mb=round(memory_mb, 2),
            quality_score=quality_score,
            column_profiles=column_profiles,
            issues=sorted(issues, key=lambda x: self._severity_weight(x.severity), reverse=True),
            total_missing_cells=int(df.isnull().sum().sum()),
            total_duplicate_rows=int(df.duplicated().sum())
        )
    
    def _load_data(self, file_path: str) -> pd.DataFrame:
        """Load data from various file formats."""
        path = Path(file_path)
        
        if path.suffix == '.csv':
            return pd.read_csv(file_path)
        elif path.suffix == '.parquet':
            return pd.read_parquet(file_path)
        elif path.suffix in ['.xlsx', '.xls']:
            return pd.read_excel(file_path)
        elif path.suffix == '.json':
            return pd.read_json(file_path)
        else:
            raise ValueError(f"Unsupported file format: {path.suffix}")
    
    def _profile_column(self, df: pd.DataFrame, column: str) -> ColumnProfile:
        """Generate statistical profile for a single column."""
        col_data = df[column]
        
        profile = ColumnProfile(
            column_name=column,
            data_type=str(col_data.dtype),
            null_count=int(col_data.isnull().sum()),
            null_percentage=round(col_data.isnull().sum() / len(col_data) * 100, 2),
            unique_count=int(col_data.nunique()),
            unique_percentage=round(col_data.nunique() / len(col_data) * 100, 2)
        )
        
        # Numeric statistics
        if pd.api.types.is_numeric_dtype(col_data):
            profile.mean = float(col_data.mean()) if not col_data.isnull().all() else None
            profile.median = float(col_data.median()) if not col_data.isnull().all() else None
            profile.std_dev = float(col_data.std()) if not col_data.isnull().all() else None
            profile.min_value = float(col_data.min()) if not col_data.isnull().all() else None
            profile.max_value = float(col_data.max()) if not col_data.isnull().all() else None
        
        # String statistics
        elif pd.api.types.is_string_dtype(col_data) or col_data.dtype == object:
            str_lengths = col_data.dropna().astype(str).str.len()
            if len(str_lengths) > 0:
                profile.avg_length = float(str_lengths.mean())
                profile.max_length = int(str_lengths.max())
                profile.min_length = int(str_lengths.min())
        
        # Top values
        top_values = col_data.value_counts().head(5).to_dict()
        profile.top_values = {str(k): int(v) for k, v in top_values.items()}
        
        return profile
    
    def _detect_missing_values(self, df: pd.DataFrame) -> List[DataQualityIssue]:
        """Detect columns with significant missing values."""
        issues = []
        
        for column in df.columns:
            missing_count = df[column].isnull().sum()
            missing_pct = (missing_count / len(df)) * 100
            
            if missing_pct > self.missing_threshold:
                severity = self._classify_missing_severity(missing_pct)
                
                issues.append(DataQualityIssue(
                    column_name=column,
                    issue_type="missing_values",
                    severity=severity,
                    affected_rows=int(missing_count),
                    percentage=round(missing_pct, 2),
                    description=f"{missing_pct:.1f}% of values are missing in '{column}', "
                               f"which may impact analysis and model training",
                    sample_values=None
                ))
        
        return issues
    
    def _detect_outliers(self, df: pd.DataFrame) -> List[DataQualityIssue]:
        """Detect statistical outliers in numeric columns."""
        issues = []
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        for column in numeric_cols:
            col_data = df[column].dropna()
            
            if len(col_data) < 10:  # Need sufficient data
                continue
            
            mean = col_data.mean()
            std = col_data.std()
            
            if std == 0:  # All values are the same
                continue
            
            outliers = col_data[np.abs(col_data - mean) > self.outlier_std_threshold * std]
            outlier_count = len(outliers)
            outlier_pct = (outlier_count / len(col_data)) * 100
            
            if outlier_count > 0 and outlier_pct > 0.5:  # At least 0.5% outliers
                issues.append(DataQualityIssue(
                    column_name=column,
                    issue_type="outliers",
                    severity="medium",
                    affected_rows=outlier_count,
                    percentage=round(outlier_pct, 2),
                    description=f"{outlier_count} values in '{column}' are >{self.outlier_std_threshold} "
                               f"standard deviations from mean (mean={mean:.2f}, std={std:.2f})",
                    sample_values=outliers.head(5).tolist()
                ))
        
        return issues
    
    def _detect_type_mismatches(self, df: pd.DataFrame) -> List[DataQualityIssue]:
        """Detect type inconsistencies and parsing failures."""
        issues = []
        
        # Check for numeric columns stored as strings
        for column in df.select_dtypes(include=['object']).columns:
            col_data = df[column].dropna()
            
            if len(col_data) == 0:
                continue
            
            # Try to convert to numeric
            numeric_conversion = pd.to_numeric(col_data, errors='coerce')
            failed_conversion = numeric_conversion.isnull()
            original_not_null = col_data.notna()
            
            # Count values that failed conversion (but weren't originally null)
            type_issues = failed_conversion.sum()
            
            if type_issues > 0:
                type_pct = (type_issues / len(col_data)) * 100
                
                if type_pct > 5:  # More than 5% have issues
                    sample_bad = col_data[failed_conversion].head(5).tolist()
                    
                    issues.append(DataQualityIssue(
                        column_name=column,
                        issue_type="type_mismatch",
                        severity="high" if type_pct > 20 else "medium",
                        affected_rows=int(type_issues),
                        percentage=round(type_pct, 2),
                        description=f"{type_issues} values in '{column}' cannot be parsed as numbers "
                                   f"despite appearing to be numeric data",
                        sample_values=sample_bad
                    ))
        
        # Check for date columns
        date_keywords = ['date', 'time', 'timestamp', 'created', 'updated', 'modified']
        for column in df.columns:
            if any(keyword in column.lower() for keyword in date_keywords):
                if df[column].dtype == 'object':
                    col_data = df[column].dropna()
                    date_conversion = pd.to_datetime(col_data, errors='coerce')
                    failed = date_conversion.isnull().sum()
                    
                    if failed > 0:
                        fail_pct = (failed / len(col_data)) * 100
                        if fail_pct > 5:
                            issues.append(DataQualityIssue(
                                column_name=column,
                                issue_type="type_mismatch",
                                severity="critical" if fail_pct > 20 else "high",
                                affected_rows=int(failed),
                                percentage=round(fail_pct, 2),
                                description=f"{failed} values in '{column}' have invalid date formats",
                                sample_values=col_data[date_conversion.isnull()].head(5).tolist()
                            ))
        
        return issues
    
    def _detect_duplicates(self, df: pd.DataFrame) -> List[DataQualityIssue]:
        """Detect duplicate rows and values in unique columns."""
        issues = []
        
        # Check for duplicate rows
        duplicate_rows = df.duplicated().sum()
        if duplicate_rows > 0:
            dup_pct = (duplicate_rows / len(df)) * 100
            
            if dup_pct > self.duplicate_threshold:
                issues.append(DataQualityIssue(
                    column_name="__all__",
                    issue_type="duplicates",
                    severity="high" if dup_pct > 10 else "medium",
                    affected_rows=int(duplicate_rows),
                    percentage=round(dup_pct, 2),
                    description=f"{duplicate_rows} completely duplicate rows found, "
                               f"which may indicate data collection issues"
                ))
        
        # Check for duplicates in ID-like columns
        id_keywords = ['id', 'key', 'uuid', 'identifier', 'code', 'number']
        for column in df.columns:
            if any(keyword in column.lower() for keyword in id_keywords):
                duplicates = df[column].duplicated().sum()
                if duplicates > 0:
                    dup_pct = (duplicates / len(df)) * 100
                    
                    issues.append(DataQualityIssue(
                        column_name=column,
                        issue_type="duplicates",
                        severity="critical",
                        affected_rows=int(duplicates),
                        percentage=round(dup_pct, 2),
                        description=f"{duplicates} duplicate values in '{column}', "
                                   f"which should be a unique identifier"
                    ))
        
        return issues
    
    def _detect_invalid_values(self, df: pd.DataFrame) -> List[DataQualityIssue]:
        """Detect semantically invalid values (negative quantities, future dates, etc.)."""
        issues = []
        
        # Check for negative values in quantity/amount columns
        quantity_keywords = ['quantity', 'amount', 'count', 'price', 'cost', 'total', 'qty']
        for column in df.select_dtypes(include=[np.number]).columns:
            if any(keyword in column.lower() for keyword in quantity_keywords):
                negative_count = (df[column] < 0).sum()
                if negative_count > 0:
                    neg_pct = (negative_count / len(df)) * 100
                    
                    issues.append(DataQualityIssue(
                        column_name=column,
                        issue_type="invalid_values",
                        severity="high",
                        affected_rows=int(negative_count),
                        percentage=round(neg_pct, 2),
                        description=f"{negative_count} negative values in '{column}', "
                                   f"which should only contain positive quantities"
                    ))
        
        return issues
    
    def _classify_missing_severity(self, missing_pct: float) -> str:
        """Classify severity based on percentage of missing values."""
        if missing_pct > 50:
            return "critical"
        elif missing_pct > 20:
            return "high"
        elif missing_pct > 10:
            return "medium"
        else:
            return "low"
    
    def _calculate_quality_score(
        self, 
        df: pd.DataFrame, 
        issues: List[DataQualityIssue]
    ) -> float:
        """
        Calculate overall quality score (0-100).
        
        Weights:
        - Completeness (40%): Based on missing values
        - Validity (30%): Based on type mismatches and invalid values
        - Consistency (20%): Based on outliers
        - Uniqueness (10%): Based on duplicates
        """
        # Completeness score
        total_cells = df.shape[0] * df.shape[1]
        missing_cells = df.isnull().sum().sum()
        completeness = (1 - missing_cells / total_cells) * 100 if total_cells > 0 else 0
        
        # Validity score (deduct points for type issues and invalid values)
        validity_deduction = sum(
            issue.percentage for issue in issues 
            if issue.issue_type in ["type_mismatch", "invalid_values"]
        )
        validity = max(0, 100 - validity_deduction)
        
        # Consistency score (deduct points for outliers)
        consistency_deduction = sum(
            issue.percentage for issue in issues 
            if issue.issue_type == "outliers"
        ) * 2  # Weight outliers less
        consistency = max(0, 100 - consistency_deduction)
        
        # Uniqueness score (deduct points for duplicates)
        uniqueness_deduction = sum(
            issue.percentage for issue in issues 
            if issue.issue_type == "duplicates"
        )
        uniqueness = max(0, 100 - uniqueness_deduction)
        
        # Weighted average
        quality_score = (
            0.40 * completeness +
            0.30 * validity +
            0.20 * consistency +
            0.10 * uniqueness
        )
        
        return round(quality_score, 2)
    
    def _severity_weight(self, severity: str) -> int:
        """Convert severity to numeric weight for sorting."""
        weights = {"critical": 4, "high": 3, "medium": 2, "low": 1}
        return weights.get(severity, 0)


# Example usage
if __name__ == "__main__":
    # Example: Profile a sample dataset
    agent = ProfilingAgent()
    
    # Create sample data for testing
    sample_data = pd.DataFrame({
        'customer_id': [1, 2, 3, 4, 5, 5, 7, 8, 9, 10],  # Duplicate ID
        'customer_email': ['a@test.com', 'b@test.com', None, None, 'e@test.com', 
                          'f@test.com', 'g@test.com', None, 'i@test.com', 'j@test.com'],
        'order_amount': [100.0, 200.0, 150.0, 10000.0, 180.0, 220.0, 190.0, 170.0, 160.0, 185.0],  # Outlier
        'order_date': ['2024-01-01', '2024-01-02', '2024-13-45', '2024-01-04', 
                      '2024-01-05', '2024-01-06', 'invalid', '2024-01-08', '2024-01-09', '2024-01-10']
    })
    
    sample_data.to_csv('sample_data.csv', index=False)
    
    report = agent.profile_dataset('sample_data.csv')
    print(json.dumps(report.model_dump(), indent=2, default=str))