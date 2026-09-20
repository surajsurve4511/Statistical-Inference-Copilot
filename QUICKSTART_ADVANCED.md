# Quick Start Guide - Advanced Statistical Analysis

## Installation

1. **Install new dependencies:**
```bash
pip install -r requirements.txt
```

The new packages include:
- `scipy` - Advanced statistical functions
- `statsmodels` - Statistical modeling
- `pingouin` - Statistical tests

## Quick Examples

### 1. Comprehensive Descriptive Statistics

```python
from utils.statistical_engine import AdvancedStatisticalEngine

engine = AdvancedStatisticalEngine()
stats = engine.comprehensive_descriptive_stats(data['column'])

# Results include:
print(stats['central_tendency'])  # mean, median, mode, trimmed means
print(stats['dispersion'])        # std, IQR, MAD, CV
print(stats['shape'])             # skewness, kurtosis
print(stats['percentiles'])       # Full percentile distribution
```

### 2. Generate Natural Language Explanation

```python
from utils.nlg_engine import StatisticalNarrativeGenerator

nlg = StatisticalNarrativeGenerator()
narrative = nlg.generate_comprehensive_narrative(
    variable_name='sales',
    stats=stats,
    context="Monthly sales data from 2023"
)
print(narrative)
```

Output example:
```
### Analysis of sales

**Data Overview:** This analysis is based on 365 complete observations...
**Central Tendency:** The average value is $45,234...
**Variability:** The data shows moderate variability (CV = 23.4%)...
```

### 3. Test for Normality

```python
# Multiple normality tests at once
normality = engine.comprehensive_normality_tests(data['column'])

# Generate explanation
norm_narrative = nlg.generate_normality_narrative('column', normality)
print(norm_narrative)
```

### 4. Detect Outliers

```python
# Use 3 different methods
outliers = engine.comprehensive_outlier_detection(data['column'])

# Results show:
print(outliers['methods']['z_score'])    # Z-score method
print(outliers['methods']['iqr'])        # IQR method
print(outliers['methods']['modified_z_score'])  # MAD method
print(outliers['summary'])               # Consensus

# Get narrative
outlier_narrative = nlg.generate_outlier_narrative('column', outliers)
print(outlier_narrative)
```

### 5. Compare Two Groups

```python
group1 = data[data['treatment'] == 'A']['outcome']
group2 = data[data['treatment'] == 'B']['outcome']

# Automatic test selection based on assumptions
results = engine.comprehensive_two_sample_test(group1, group2)

# Check what test was recommended
print(results['recommendation'])

# Get narrative explanation
test_narrative = nlg.generate_test_narrative("Treatment Effect", results)
print(test_narrative)
```

### 6. Correlation Analysis

```python
# Analyze all numeric columns
numeric_data = df.select_dtypes(include=[np.number])
corr_results = engine.correlation_analysis(numeric_data)

# Find significant correlations
sig_pairs = corr_results['correlations']['pearson']['significant_pairs']

for pair in sig_pairs:
    narrative = nlg.generate_correlation_narrative(
        pair['variable1'],
        pair['variable2'],
        {'pearson': {'coefficient': pair['correlation'], 
                     'p_value': pair['p_value']}}
    )
    print(narrative)
```

### 7. Principal Component Analysis

```python
# Reduce dimensionality
pca_results = engine.principal_component_analysis(numeric_data, n_components=3)

print(f"Explained variance: {pca_results['explained_variance_ratio']}")
print(f"Cumulative variance: {pca_results['cumulative_variance_ratio']}")
print(f"Recommendation: {pca_results['interpretation']}")
```

### 8. Intelligent Insights

```python
from utils.insight_generator import IntelligentInsightGenerator

insight_gen = IntelligentInsightGenerator()

# Automatically find patterns, anomalies, and issues
insights = insight_gen.analyze_and_generate_insights(dataframe)

# Get formatted report
report = insight_gen.format_insights_for_report()
print(report)

# Access individual insights
for insight in insights:
    print(f"\n{insight.severity.value.upper()}: {insight.title}")
    print(insight.description)
    print("Recommendations:")
    for rec in insight.recommendations:
        print(f"  - {rec}")
```

### 9. Full Comprehensive Analysis

```python
from agents.eda_agent import EDAAgent
import asyncio

async def analyze():
    eda = EDAAgent()
    
    # Create dataset profile
    profile = {
        "shape": df.shape,
        "columns": {
            col: {"data_type": "numeric" if df[col].dtype in ['int64', 'float64'] 
                  else "categorical"} 
            for col in df.columns
        }
    }
    
    # Run everything
    results = await eda.perform_comprehensive_analysis(df, profile)
    
    # Results include:
    print(results['comprehensive_stats'])      # All descriptive stats
    print(results['normality_tests'])          # Normality for each variable
    print(results['distribution_fitting'])     # Best-fit distributions
    print(results['outlier_analysis'])         # Outlier detection
    print(results['correlation_analysis'])     # Correlations
    print(results['pca_analysis'])             # PCA if applicable
    print(results['narratives'])               # All narratives
    print(results['intelligent_insights'])     # All insights
    
    return results

results = asyncio.run(analyze())
```

## Common Workflows

### Workflow 1: Data Quality Check

```python
# Quick data quality assessment
insights = insight_gen.analyze_and_generate_insights(df)

# Filter for warnings and critical issues
issues = [i for i in insights if i.severity.value in ['critical', 'high']]

for issue in issues:
    print(f"⚠️  {issue.title}")
    print(f"   {issue.description}")
```

### Workflow 2: Variable Characterization

```python
# Deep dive on one variable
var = 'sales'

# 1. Descriptive stats
stats = engine.comprehensive_descriptive_stats(df[var])

# 2. Check normality
normality = engine.comprehensive_normality_tests(df[var])

# 3. Find outliers
outliers = engine.comprehensive_outlier_detection(df[var])

# 4. Fit distributions
dist_fit = engine.distribution_fitting(df[var])

# 5. Generate complete narrative
narrative = nlg.generate_comprehensive_narrative(var, stats)
print(narrative)
```

### Workflow 3: Group Comparison Study

```python
# Compare groups
for group_var in categorical_columns:
    unique_groups = df[group_var].unique()
    
    if len(unique_groups) == 2:  # Binary comparison
        for outcome_var in numeric_columns:
            g1 = df[df[group_var] == unique_groups[0]][outcome_var]
            g2 = df[df[group_var] == unique_groups[1]][outcome_var]
            
            results = engine.comprehensive_two_sample_test(g1, g2)
            
            if results['tests']['welch_t_test']['significant']:
                narrative = nlg.generate_test_narrative(
                    f"{outcome_var} by {group_var}",
                    results
                )
                print(narrative)
```

### Workflow 4: Relationship Exploration

```python
# Find all significant relationships
corr_results = engine.correlation_analysis(df[numeric_columns])
sig_pairs = corr_results['correlations']['pearson']['significant_pairs']

# Sort by strength
sig_pairs.sort(key=lambda x: abs(x['correlation']), reverse=True)

# Report top 5
for pair in sig_pairs[:5]:
    print(f"\n{pair['variable1']} ↔ {pair['variable2']}")
    print(f"Correlation: {pair['correlation']:.3f} ({pair['strength']})")
    print(f"P-value: {pair['p_value']:.4f}")
```

## Output Interpretation

### Descriptive Statistics
- **CV < 15%**: Low variability
- **CV 15-30%**: Moderate variability  
- **CV > 30%**: High variability

### Skewness
- **|skew| < 0.5**: Approximately symmetric
- **skew > 1**: Right-skewed (long right tail)
- **skew < -1**: Left-skewed (long left tail)

### Effect Sizes (Cohen's d)
- **< 0.2**: Negligible
- **0.2 - 0.5**: Small
- **0.5 - 0.8**: Medium
- **> 0.8**: Large

### Correlation Strength
- **|r| < 0.3**: Weak
- **|r| 0.3 - 0.5**: Moderate
- **|r| 0.5 - 0.7**: Strong
- **|r| > 0.7**: Very strong

## Tips & Best Practices

1. **Always check assumptions** before interpreting parametric tests
2. **Review narratives** alongside raw statistics for context
3. **Prioritize insights** by severity and confidence
4. **Investigate outliers** before removing them
5. **Consider effect sizes** not just p-values
6. **Use robust methods** for non-normal data
7. **Document your findings** using the generated narratives

## Running the Demo

```bash
python demo_advanced_stats.py
```

This will:
- Generate sample data
- Run all analyses
- Create narratives
- Generate insights
- Save results to `reports/demo_output/`

## Troubleshooting

### "Module not found" errors
```bash
pip install -r requirements.txt
```

### "No module named utils"
Make sure you're running from the project root directory.

### Memory issues with large datasets
Limit the number of variables analyzed or use sampling:
```python
# Analyze first 10 numeric columns only
numeric_cols = df.select_dtypes(include=[np.number]).columns[:10]
```

## More Information

See `ADVANCED_FEATURES.md` for complete documentation.
