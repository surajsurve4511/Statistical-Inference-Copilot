# Advanced Statistical Analysis Enhancement

## Overview

This enhancement adds comprehensive statistical analysis capabilities with natural language generation to the Statistical Inference Copilot. The system now performs advanced statistical computations and generates human-readable insights automatically.

## New Features

### 1. **Advanced Statistical Engine** (`utils/statistical_engine.py`)

Provides comprehensive statistical analysis capabilities:

#### Descriptive Statistics
- **Central Tendency**: Mean, median, mode, trimmed mean, geometric mean, harmonic mean
- **Dispersion**: Variance, standard deviation, IQR, MAD, coefficient of variation
- **Shape**: Skewness, kurtosis (excess and regular)
- **Percentiles**: Full distribution percentiles (5th, 10th, 25th, 50th, 75th, 90th, 95th)
- **Robust Statistics**: Winsorized mean, trimmed standard deviation
- **Confidence Intervals**: 95% and 99% CI for means

#### Distribution Analysis
- **Normality Tests**:
  - Shapiro-Wilk test
  - Anderson-Darling test
  - Kolmogorov-Smirnov test
  - Jarque-Bera test
  - D'Agostino-Pearson test
  
- **Distribution Fitting**:
  - Fits 10+ distributions (normal, lognormal, exponential, gamma, beta, Weibull, etc.)
  - Goodness-of-fit tests (KS, Anderson-Darling)
  - Model selection criteria (AIC, BIC)
  - Automatic best-fit recommendation

#### Inferential Statistics
- **Two-Sample Tests**:
  - Student's t-test (equal variance)
  - Welch's t-test (unequal variance)
  - Paired t-test
  - Mann-Whitney U test (non-parametric)
  - Wilcoxon signed-rank test (paired non-parametric)
  
- **Effect Sizes**:
  - Cohen's d
  - Hedges' g
  - Glass's delta
  - Common language effect size
  
- **Assumption Checks**:
  - Normality testing (Shapiro-Wilk)
  - Homogeneity of variance (Levene's test)
  - Automatic test selection based on assumptions

#### Multivariate Analysis
- **Principal Component Analysis**:
  - Explained variance analysis
  - Component loadings
  - Kaiser criterion
  - Scree plot data
  - Dimensionality reduction recommendations

- **Correlation Analysis**:
  - Pearson correlation with significance tests
  - Spearman rank correlation
  - Kendall's tau
  - Identification of significant correlation pairs
  - Correlation strength interpretation

#### Categorical Analysis
- **Chi-Square Tests**:
  - Chi-square test of independence
  - Fisher's exact test (2x2 tables)
  - Cramér's V effect size
  - Expected frequencies
  - Contingency table analysis

#### Outlier Detection
- **Multiple Detection Methods**:
  - Z-score method (3σ rule)
  - IQR method (1.5 × IQR rule)
  - Modified Z-score (MAD-based)
  - Comparison across methods
  - Consensus outlier identification

### 2. **Natural Language Generation Engine** (`utils/nlg_engine.py`)

Converts statistical results into human-readable narratives:

#### Narrative Types
- **Descriptive Statistics Narratives**: 
  - Explains central tendency, dispersion, shape
  - Contextualizes percentiles
  - Interprets confidence intervals
  
- **Hypothesis Test Narratives**:
  - Describes sample characteristics
  - Explains assumption checks
  - Interprets test results in plain language
  - Provides actionable conclusions
  
- **Correlation Narratives**:
  - Describes relationship direction and strength
  - Explains practical significance
  - Interprets shared variance (R²)
  
- **Normality Assessment Narratives**:
  - Summarizes multiple test results
  - Provides overall conclusion
  - Recommends appropriate methods
  
- **Outlier Narratives**:
  - Explains detection methods
  - Quantifies outlier prevalence
  - Provides investigation recommendations
  
- **Dataset Summary Narratives**:
  - Overall data characteristics
  - Data quality assessment
  - Variable type summary

#### Key Features
- Context-aware explanations
- Statistical literacy-appropriate language
- Practical interpretation of results
- Actionable recommendations
- Educational insights

### 3. **Intelligent Insight Generator** (`utils/insight_generator.py`)

Automatically identifies patterns, anomalies, and relationships:

#### Insight Types
- **PATTERN**: Regular patterns in data
- **ANOMALY**: Unusual observations or outliers
- **RELATIONSHIP**: Correlations and associations
- **TREND**: Temporal or sequential patterns
- **DISTRIBUTION**: Shape and spread characteristics
- **COMPARISON**: Group differences
- **RECOMMENDATION**: Suggested actions
- **WARNING**: Data quality concerns

#### Severity Levels
- **CRITICAL**: Requires immediate attention
- **HIGH**: Important findings
- **MEDIUM**: Notable patterns
- **LOW**: Minor observations
- **INFO**: General information

#### Automatic Detection
- High variability detection
- Skewness identification
- Outlier flagging
- Missing data warnings
- Imbalanced category detection
- High cardinality warnings
- Strong correlation identification
- Significant group differences
- Data quality assessment

#### Each Insight Includes
- Type and severity classification
- Clear title and description
- Supporting evidence (statistics)
- Actionable recommendations
- Involved variables
- Confidence score (0-1)

### 4. **Enhanced EDA Agent**

The EDA agent now includes:

#### New Method: `perform_comprehensive_analysis()`
Performs end-to-end statistical analysis:
1. Comprehensive descriptive statistics for all numeric variables
2. Normality testing with multiple methods
3. Distribution fitting and selection
4. Outlier detection using multiple approaches
5. Correlation analysis with significance testing
6. Principal Component Analysis (when applicable)
7. Natural language narrative generation
8. Intelligent insight generation

#### Outputs
- Complete statistical summaries
- Multiple narrative explanations
- Prioritized insights with recommendations
- Visual-ready data structures
- Actionable conclusions

## Usage Examples

### Basic Usage

```python
from agents.eda_agent import EDAAgent
from utils.statistical_engine import AdvancedStatisticalEngine
from utils.nlg_engine import StatisticalNarrativeGenerator
from utils.insight_generator import IntelligentInsightGenerator

# Initialize
stat_engine = AdvancedStatisticalEngine()
nlg_engine = StatisticalNarrativeGenerator()
insight_generator = IntelligentInsightGenerator()

# Comprehensive descriptive statistics
stats = stat_engine.comprehensive_descriptive_stats(data['variable'])

# Generate narrative
narrative = nlg_engine.generate_comprehensive_narrative(
    variable_name='income',
    stats=stats,
    context="Employee salary data"
)
print(narrative)

# Generate insights
insights = insight_generator.analyze_and_generate_insights(dataframe)
report = insight_generator.format_insights_for_report(insights)
print(report)
```

### Full Analysis Pipeline

```python
import asyncio
from agents.eda_agent import EDAAgent

async def analyze_data():
    eda_agent = EDAAgent()
    
    # Prepare dataset profile
    dataset_profile = {
        "shape": df.shape,
        "columns": {col: {"data_type": "numeric" if df[col].dtype in ['int64', 'float64'] else "categorical"} 
                   for col in df.columns}
    }
    
    # Run comprehensive analysis
    results = await eda_agent.perform_comprehensive_analysis(df, dataset_profile)
    
    # Access results
    print(f"Variables analyzed: {results['summary']['variables_analyzed']}")
    print(f"Insights generated: {results['summary']['insights_generated']}")
    
    # Access narratives
    for name, narrative in results['narratives'].items():
        print(f"\n{name}:\n{narrative}")
    
    # Access insights
    for insight in results['intelligent_insights']:
        print(f"\n{insight['title']}")
        print(f"Severity: {insight['severity']}")
        print(f"{insight['description']}")

asyncio.run(analyze_data())
```

### Specific Statistical Tests

```python
# Two-sample comparison with narratives
group1 = df[df['treatment'] == 'A']['outcome']
group2 = df[df['treatment'] == 'B']['outcome']

test_results = stat_engine.comprehensive_two_sample_test(group1, group2)
narrative = nlg_engine.generate_test_narrative("Treatment Comparison", test_results)
print(narrative)

# Correlation analysis with interpretation
corr_results = stat_engine.correlation_analysis(df[numeric_columns])
narrative = nlg_engine.generate_correlation_narrative('var1', 'var2', corr_results)
print(narrative)
```

## Running the Demo

A comprehensive demonstration is available:

```bash
python demo_advanced_stats.py
```

This demo:
1. Creates a sample dataset
2. Performs all types of statistical analyses
3. Generates natural language narratives
4. Produces intelligent insights
5. Saves results to `reports/demo_output/`

## Output Examples

### Descriptive Statistics Narrative

```
### Analysis of income

**Data Overview:** This analysis is based on 500 complete observations with no missing values.

**Central Tendency:** The average value is 45,234.56, which is notably higher than the median of 
38,912.34. This indicates the presence of some unusually high values that pull the average upward, 
while half the observations fall below the median value.

**Variability:** The data exhibits high variability (CV = 52.3%), indicating substantial differences 
between observations. The standard deviation is 23,651.89, which means about 68% of values typically 
fall within ±23,651.89 of the mean.

**Distribution Shape:** The distribution is right-skewed (skewness = 1.45), meaning there's a long 
tail extending toward higher values. This is common when there's a natural lower boundary but 
potential for extreme high values.
```

### Intelligent Insights

```
🔴 CRITICAL Priority Insights

### 1. High Missing Data Rate: satisfaction_score
**Type:** Warning
**Variables:** satisfaction_score
**Confidence:** 95%

The variable 'satisfaction_score' has 20.5% missing values. This substantial missingness can 
seriously bias analysis results.

**Recommendations:**
- Investigate patterns in missing data (MCAR, MAR, MNAR)
- Consider multiple imputation techniques
- Evaluate whether this variable should be excluded from analysis
```

## Integration with Existing System

The enhancements integrate seamlessly with the existing architecture:

1. **EDA Agent**: Now uses advanced engines for deeper analysis
2. **Supervisor Agent**: Can leverage insights for better planning
3. **Report Generator**: Can include narratives in final reports
4. **API Endpoints**: Return enriched results with narratives

## Dependencies

New dependencies added to `requirements.txt`:
- `scipy>=1.11.4` - Advanced statistical functions
- `statsmodels>=0.14.0` - Statistical models and tests
- `pingouin>=0.5.3` - Statistical analysis toolkit

## Performance Considerations

- Analysis is performed asynchronously
- Variable limits prevent excessive computation
- Results are cached where appropriate
- Parallelization for independent analyses

## Best Practices

1. **For Large Datasets**: Limit variables analyzed or use sampling
2. **Missing Data**: Address before comprehensive analysis
3. **Interpretation**: Always review statistical assumptions
4. **Context**: Provide context for better narratives
5. **Validation**: Cross-check important findings

## Future Enhancements

Potential additions:
- Bayesian statistical methods
- Time series analysis
- Survival analysis
- Mixed-effects models
- Machine learning integration
- Interactive visualizations
- Custom narrative templates
- Multi-language support

## Support

For issues or questions:
1. Check the demo script for examples
2. Review the docstrings in each module
3. Examine the logger output for debugging
4. Refer to scientific documentation for statistical methods

## License

Same as the main project.
