🏗️ System Architecture
This document provides an in-depth look at the architectural design of the Agentic Data Quality System.

📐 High-Level Architecture
┌─────────────────────────────────────────────────────────────────┐
│                        User Interface Layer                     │
│  • CLI (coordinator.py)                                         │
│  • Python API                                                   │
│  • (Future) Web UI / REST API                                   │
└──────────────────────────┬──────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────┐
│                   Orchestration Layer                           │
│                                                                 │
│  ┌────────────────────────────────────────────────┐             │
│  │      DataQualityCoordinator                    │             │
│  │  • Workflow management                         │             │
│  │  • Agent coordination                          │             │
│  │  • Result aggregation                          │             │
│  └────────────────────────────────────────────────┘             │
└──────────────────────────┬──────────────────────────────────────┘
                           │
         ┌─────────────────┼─────────────────┐
         │                 │                 │
┌────────▼────────┐ ┌─────▼──────┐ ┌───────▼────────┐
│  Profiling      │ │  Diagnosis  │ │    Repair      │
│    Agent        │ │    Agent    │ │    Agent       │
│                 │ │  (Future)   │ │  (LLM-based)   │
│  • Statistical  │ │             │ │  • Claude API  │
│    analysis     │ │  • Root     │ │  • Strategy    │
│  • Rule-based   │ │    cause    │ │    generation  │
│    detection    │ │    analysis │ │  • Code gen    │
└────────┬────────┘ └─────┬──────┘ └───────┬────────┘
         │                │                 │
         └────────────────┼─────────────────┘
                          │
┌─────────────────────────▼──────────────────────────────────────┐
│                      Data Models Layer                         │
│                    (Pydantic Schemas)                          │
│                                                                │
│  • ProfilingReport    • RepairStrategy    • ValidationRule     │
│  • DataQualityIssue   • RepairPlan        • QualityMetrics     │
│  • ColumnProfile      • SchemaDrift       • ExecutionRecord    │
└─────────────────────────┬──────────────────────────────────────┘
                          │
┌─────────────────────────▼──────────────────────────────────────┐
│                    Storage & Processing Layer                  │
│                                                                │
│  • Pandas (in-memory processing)                               │
│  • DuckDB (SQL analytics)                                      │
│  • MLflow (experiment tracking)                                │
│  • PostgreSQL (persistent storage)                             │
└────────────────────────────────────────────────────────────────┘
🤖 Agent Architecture
1. Profiling Agent
Responsibility: Data analysis and issue detection

Components:

python
ProfilingAgent
├── _load_data()           # Multi-format file loading
├── _profile_column()      # Statistical profiling
├── _detect_missing_values()    # Missing data detection
├── _detect_outliers()     # Statistical outlier detection
├── _detect_type_mismatches()   # Type inconsistency checks
├── _detect_duplicates()   # Duplicate identification
├── _detect_invalid_values()    # Business rule validation
└── _calculate_quality_score()  # Composite scoring
Algorithm Flow:

Input: file_path
  │
  ├─> Load Data (Pandas)
  │   ├─> CSV / Parquet / Excel / JSON
  │   └─> Apply sampling if needed
  │
  ├─> Column-Level Profiling
  │   ├─> Data types
  │   ├─> Null counts
  │   ├─> Unique values
  │   ├─> Statistical moments (mean, median, std)
  │   └─> Top values
  │
  ├─> Issue Detection (Parallel)
  │   ├─> Missing Values
  │   │   └─> Threshold: configurable %
  │   │
  │   ├─> Outliers
  │   │   └─> Method: Z-score (3σ default)
  │   │
  │   ├─> Type Mismatches
  │   │   └─> Parsing validation
  │   │
  │   ├─> Duplicates
  │   │   └─> Hash-based detection
  │   │
  │   └─> Invalid Values
  │       └─> Domain-specific rules
  │
  ├─> Quality Score Calculation
  │   └─> Weighted formula:
  │       • Completeness (40%)
  │       • Validity (30%)
  │       • Consistency (20%)
  │       • Uniqueness (10%)
  │
  └─> Output: ProfilingReport
Key Design Decisions:

No LLM Usage: Statistical methods are faster, deterministic, and cheaper
Configurable Thresholds: Allow domain-specific tuning
Parallel Detection: Each issue type detected independently
Comprehensive Profiling: Both column-level and dataset-level metrics
2. Repair Agent
Responsibility: Generate intelligent repair strategies using LLM

Components:

python
RepairAgent
├── generate_repair_plan()
│   ├─> Filter issues by severity
│   ├─> Generate strategy per issue
│   └─> Determine execution order
│
├── _generate_strategy_for_issue()
│   ├─> Build context
│   ├─> Create prompt
│   ├─> Call Claude API
│   └─> Parse structured response
│
├── _build_issue_context()
│   └─> Enrich with column stats
│
└── _determine_execution_order()
    └─> Dependency-aware sorting
LLM Integration Architecture:

Issue Context
  │
  ├─> Build Rich Prompt
  │   ├─> Issue details
  │   ├─> Column statistics
  │   ├─> Sample values
  │   ├─> Dataset metadata
  │   └─> Strategy requirements
  │
  ├─> Claude API Call
  │   ├─> Model: claude-sonnet-4-20250514
  │   ├─> Temperature: 0.3 (deterministic)
  │   ├─> Max tokens: 2000
  │   └─> Response format: JSON
  │
  ├─> Parse Response
  │   ├─> Extract JSON
  │   ├─> Validate structure
  │   └─> Create Pydantic object
  │
  └─> Output: RepairStrategy
      ├─> Strategy type
      ├─> Implementation code
      ├─> Confidence score
      ├─> Rationale
      └─> Metadata
Strategy Types:

Type	Use Case	Example
imputation	Missing values	Fill with mean/median/mode
removal	Irreparable data	Drop rows/columns
transformation	Type/format issues	Parse dates, convert types
validation	Suspicious values	Flag for review
deduplication	Duplicate records	Keep first/last/best
Execution Order Logic:

python
Priority Map:
1. transformation   # Fix types first
2. imputation      # Fill missing values
3. validation      # Check constraints
4. removal         # Remove bad data
5. deduplication   # Remove duplicates last
3. Coordinator Agent
Responsibility: Workflow orchestration and result aggregation

Workflow States:

Initial
  │
  ├─> Profiling
  │   ├─> Load data
  │   ├─> Detect issues
  │   └─> Calculate quality
  │
  ├─> Decision Point
  │   ├─> Quality acceptable? → Done
  │   └─> Generate repairs? → Continue
  │
  ├─> Repair Generation
  │   ├─> Filter by severity
  │   ├─> Generate strategies
  │   └─> Create plan
  │
  ├─> Execution (Optional)
  │   ├─> Dry run first
  │   ├─> Execute in order
  │   └─> Track results
  │
  └─> Reporting
      ├─> Aggregate results
      ├─> Format output
      └─> Save artifacts
🔐 Data Flow
End-to-End Data Flow
1. User Input
   └─> file_path: str
   └─> config: DataQualityConfig (optional)

2. Profiling Stage
   Raw Data
     │
     ├─> Load & Sample
     │   └─> DataFrame
     │
     ├─> Statistical Analysis
     │   └─> ColumnProfile[]
     │
     ├─> Issue Detection
     │   └─> DataQualityIssue[]
     │
     └─> ProfilingReport
         ├─> quality_score: float
         ├─> issues: List[Issue]
         ├─> profiles: List[Profile]
         └─> metadata: Dict

3. Repair Stage
   ProfilingReport
     │
     ├─> For Each Issue
     │   │
     │   ├─> Build Context
     │   │   └─> IssueContext
     │   │
     │   ├─> LLM Call
     │   │   └─> Claude API
     │   │
     │   ├─> Parse Response
     │   │   └─> RepairStrategy
     │   │
     │   └─> Validate
     │       └─> Pydantic check
     │
     └─> RepairPlan
         ├─> strategies: List[Strategy]
         ├─> execution_order: List[int]
         └─> metadata: Dict

4. Execution Stage (Optional)
   RepairPlan + Original Data
     │
     ├─> For Each Strategy (in order)
     │   │
     │   ├─> Backup Data
     │   │
     │   ├─> Execute Code
     │   │   └─> exec() in sandbox
     │   │
     │   ├─> Validate Result
     │   │
     │   └─> Log Execution
     │       └─> RepairExecution
     │
     └─> Repaired DataFrame
         └─> Save to file

5. Output
   └─> Reports (MD/HTML/JSON)
   └─> Repaired data
   └─> Execution logs
🛡️ Security & Safety
1. Code Execution Safety
Challenge: Executing LLM-generated code is risky

Mitigations:

python
# Current (MVP):
exec_globals = {
    "df": df,
    "pd": pd,
    "np": np
}
exec(strategy.implementation_code, exec_globals)

# Future (Production):
# 1. Sandboxed execution (Docker container)
# 2. Static analysis (AST parsing)
# 3. Whitelist of allowed functions
# 4. Timeout limits
# 5. Resource limits (memory, CPU)
2. Data Privacy
Design Principles:

No data sent to LLM (only metadata and samples)
API keys stored securely (env vars)
PII detection before sampling
Audit logs for all operations
⚡ Performance Considerations
Profiling Performance
Bottlenecks:

File I/O: Loading large files
Statistical calculations: std, median
Duplicate detection: O(n) comparisons
Optimizations:

python
# 1. Sampling for large datasets
if len(df) > 100_000:
    df_sample = df.sample(n=10_000)

# 2. Parallel column profiling
from multiprocessing import Pool
profiles = pool.map(profile_column, columns)

# 3. Incremental statistics (future)
# Use online algorithms for mean/variance
LLM Call Efficiency
Strategies:

Batching: Generate multiple strategies per call
Caching: Store common repair patterns
Async calls: Parallel strategy generation
Token optimization: Concise prompts
🔌 Extension Points
1. Custom Detection Rules
python
class CustomAgent(ProfilingAgent):
    def _detect_business_rules(self, df):
        """Add domain-specific checks."""
        issues = []
        # Your logic here
        return issues
2. Custom Repair Strategies
python
def custom_repair_handler(issue: DataQualityIssue) -> RepairStrategy:
    """Custom repair logic."""
    return RepairStrategy(...)

repair_agent.register_handler("custom_type", custom_repair_handler)
3. Custom Storage Backends
python
class PostgresStorage:
    def save_report(self, report: ProfilingReport):
        # Save to PostgreSQL
        pass

coordinator.set_storage_backend(PostgresStorage())
📊 Data Models
Pydantic Schema Hierarchy
BaseModel (Pydantic)
  │
  ├─> DataQualityIssue
  │   ├─> column_name: str
  │   ├─> issue_type: Literal
  │   ├─> severity: Literal
  │   └─> metadata: Dict
  │
  ├─> ColumnProfile
  │   ├─> column_name: str
  │   ├─> data_type: str
  │   ├─> statistics: Dict
  │   └─> top_values: Dict
  │
  ├─> ProfilingReport
  │   ├─> dataset_name: str
  │   ├─> quality_score: float
  │   ├─> issues: List[Issue]
  │   └─> profiles: List[Profile]
  │
  ├─> RepairStrategy
  │   ├─> strategy_type: Literal
  │   ├─> implementation_code: str
  │   ├─> confidence_score: float
  │   └─> metadata: Dict
  │
  └─> RepairPlan
      ├─> strategies: List[Strategy]
      ├─> execution_order: List[int]
      └─> metadata: Dict
Validation Rules:

All percentages: 0-100
Quality scores: 0-100
Confidence: 0-1
Required fields validated
Type checking enforced
🚀 Deployment Architecture (Future)
┌──────────────────────────────────────────────┐
│              Load Balancer (nginx)           │
└──────────────────┬───────────────────────────┘
                   │
        ┌──────────┴──────────┐
        │                     │
┌───────▼────────┐  ┌────────▼────────┐
│  FastAPI App 1 │  │  FastAPI App 2  │
│  • REST API    │  │  • REST API     │
│  • WebSocket   │  │  • WebSocket    │
└───────┬────────┘  └────────┬────────┘
        │                     │
        └──────────┬──────────┘
                   │
┌──────────────────▼───────────────────┐
│        Message Queue (Redis)         │
└──────────────────┬───────────────────┘
                   │
        ┌──────────┴──────────┐
        │                     │
┌───────▼────────┐  ┌────────▼────────┐
│   Worker 1     │  │   Worker 2      │
│  • Profiling   │  │  • Repair Gen   │
│  • Execution   │  │  • Monitoring   │
└───────┬────────┘  └────────┬────────┘
        │                     │
        └──────────┬──────────┘
                   │
┌──────────────────▼───────────────────┐
│           PostgreSQL                 │
│  • Reports                           │
│  • Execution logs                    │
│  • Quality metrics                   │
└──────────────────────────────────────┘
📈 Scalability
Current Limits (Single Machine)
Dataset Size	Memory	Time	Status
< 1M rows	< 1GB	< 30s	✅ Good
1-10M rows	1-5GB	1-3m	⚠️ Slow
> 10M rows	> 5GB	> 5m	❌ OOM risk
Future Scaling Strategies
Distributed Processing: Spark/Dask for large files
Streaming Analysis: Process data in chunks
Incremental Updates: Track deltas, not full scans
Caching: Store profiles, reuse strategies
This architecture enables the system to be modular, extensible, and production-ready while maintaining clean separation of concerns and type safety throughout.

