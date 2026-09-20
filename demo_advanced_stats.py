"""
Enhanced Statistical Analysis Demo
Demonstrates the advanced statistical capabilities with natural language generation
"""

import pandas as pd
import numpy as np
import asyncio
from pathlib import Path
import json

from agents.eda_agent import EDAAgent
from utils.statistical_engine import AdvancedStatisticalEngine
from utils.nlg_engine import StatisticalNarrativeGenerator
from utils.insight_generator import IntelligentInsightGenerator
from utils.logger import setup_logging, get_logger

# Setup logging
setup_logging()
logger = get_logger(__name__)


async def demo_comprehensive_analysis():
    """Demonstrate comprehensive statistical analysis"""
    
    print("=" * 80)
    print("ENHANCED STATISTICAL ANALYSIS DEMONSTRATION")
    print("=" * 80)
    print()
    
    # Create sample dataset
    np.random.seed(42)
    n_samples = 500
    
    data = pd.DataFrame({
        'age': np.random.normal(35, 12, n_samples).clip(18, 80),
        'income': np.random.lognormal(10.5, 0.5, n_samples),
        'satisfaction_score': np.random.beta(8, 2, n_samples) * 100,
        'experience_years': np.random.gamma(2, 2, n_samples),
        'performance_rating': np.random.choice([1, 2, 3, 4, 5], n_samples, p=[0.05, 0.15, 0.40, 0.30, 0.10]),
        'department': np.random.choice(['Sales', 'Engineering', 'Marketing', 'HR'], n_samples, p=[0.3, 0.35, 0.25, 0.1]),
        'gender': np.random.choice(['Male', 'Female'], n_samples),
        'remote_work': np.random.choice(['Yes', 'No'], n_samples, p=[0.6, 0.4])
    })
    
    # Add some outliers
    data.loc[np.random.choice(data.index, 10), 'income'] *= 3
    
    # Add some missing values
    data.loc[np.random.choice(data.index, 20), 'satisfaction_score'] = np.nan
    data.loc[np.random.choice(data.index, 15), 'experience_years'] = np.nan
    
    print(f"Generated sample dataset: {data.shape[0]} rows × {data.shape[1]} columns")
    print()
    
    # Initialize engines
    stat_engine = AdvancedStatisticalEngine()
    nlg_engine = StatisticalNarrativeGenerator()
    insight_generator = IntelligentInsightGenerator()
    eda_agent = EDAAgent()
    
    # 1. Comprehensive Descriptive Statistics with Narratives
    print("\n" + "=" * 80)
    print("1. COMPREHENSIVE DESCRIPTIVE STATISTICS")
    print("=" * 80)
    
    variable = 'income'
    print(f"\nAnalyzing variable: {variable}")
    print("-" * 80)
    
    stats = stat_engine.comprehensive_descriptive_stats(data[variable])
    narrative = nlg_engine.generate_comprehensive_narrative(
        variable_name=variable,
        stats=stats,
        context="Employee compensation data from a mid-sized company"
    )
    
    print(narrative)
    
    # 2. Normality Tests with Interpretation
    print("\n" + "=" * 80)
    print("2. NORMALITY ASSESSMENT")
    print("=" * 80)
    
    print(f"\nTesting normality for: {variable}")
    print("-" * 80)
    
    normality_results = stat_engine.comprehensive_normality_tests(data[variable])
    norm_narrative = nlg_engine.generate_normality_narrative(variable, normality_results)
    
    print(norm_narrative)
    
    # 3. Outlier Detection with Explanation
    print("\n" + "=" * 80)
    print("3. OUTLIER DETECTION")
    print("=" * 80)
    
    print(f"\nDetecting outliers in: {variable}")
    print("-" * 80)
    
    outlier_results = stat_engine.comprehensive_outlier_detection(data[variable])
    outlier_narrative = nlg_engine.generate_outlier_narrative(variable, outlier_results)
    
    print(outlier_narrative)
    
    # 4. Distribution Fitting
    print("\n" + "=" * 80)
    print("4. DISTRIBUTION FITTING")
    print("=" * 80)
    
    print(f"\nFitting distributions to: {variable}")
    print("-" * 80)
    
    dist_results = stat_engine.distribution_fitting(data[variable])
    if "best_fit" in dist_results:
        best = dist_results["best_fit"]
        print(f"Best fitting distribution: {best['distribution']}")
        print(f"AIC: {best['aic']:.2f}")
        print(f"K-S test p-value: {best['ks_pvalue']:.4f}")
        print(f"\nRecommendation: {dist_results['recommendation']}")
    
    # 5. Two-Sample Comparison
    print("\n" + "=" * 80)
    print("5. GROUP COMPARISON ANALYSIS")
    print("=" * 80)
    
    print(f"\nComparing {variable} between Remote Work groups")
    print("-" * 80)
    
    group1 = data[data['remote_work'] == 'Yes']['income']
    group2 = data[data['remote_work'] == 'No']['income']
    
    test_results = stat_engine.comprehensive_two_sample_test(group1, group2, paired=False)
    test_narrative = nlg_engine.generate_test_narrative("Income Comparison: Remote vs Office", test_results)
    
    print(test_narrative)
    
    # 6. Correlation Analysis
    print("\n" + "=" * 80)
    print("6. CORRELATION ANALYSIS")
    print("=" * 80)
    
    print("\nAnalyzing relationships between numeric variables")
    print("-" * 80)
    
    numeric_data = data.select_dtypes(include=[np.number])
    corr_results = stat_engine.correlation_analysis(numeric_data)
    
    if "correlations" in corr_results and "pearson" in corr_results["correlations"]:
        sig_pairs = corr_results["correlations"]["pearson"].get("significant_pairs", [])
        print(f"\nFound {len(sig_pairs)} significant correlations:")
        
        for pair in sig_pairs[:3]:  # Show top 3
            corr_narrative = nlg_engine.generate_correlation_narrative(
                var1=pair["variable1"],
                var2=pair["variable2"],
                corr_results={"pearson": {"coefficient": pair["correlation"], 
                                         "p_value": pair["p_value"]}}
            )
            print(corr_narrative)
    
    # 7. Principal Component Analysis
    print("\n" + "=" * 80)
    print("7. PRINCIPAL COMPONENT ANALYSIS")
    print("=" * 80)
    
    print("\nReducing dimensionality of numeric variables")
    print("-" * 80)
    
    pca_results = stat_engine.principal_component_analysis(numeric_data, n_components=3)
    
    if "explained_variance_ratio" in pca_results:
        print(f"\nNumber of components: {pca_results['n_components']}")
        print(f"Explained variance ratios: {[f'{x:.2%}' for x in pca_results['explained_variance_ratio']]}")
        print(f"Cumulative variance: {[f'{x:.2%}' for x in pca_results['cumulative_variance_ratio']]}")
        
        interp = pca_results['interpretation']
        print(f"\nInterpretation:")
        print(f"  - Kaiser criterion suggests: {interp['kaiser_criterion']} components")
        print(f"  - Components for 80% variance: {interp['variance_80_components']}")
        print(f"  - Components for 90% variance: {interp['variance_90_components']}")
    
    # 8. Intelligent Insight Generation
    print("\n" + "=" * 80)
    print("8. INTELLIGENT INSIGHTS")
    print("=" * 80)
    
    print("\nGenerating intelligent insights from the data...")
    print("-" * 80)
    
    insights = insight_generator.analyze_and_generate_insights(data)
    insights_report = insight_generator.format_insights_for_report(insights)
    
    print(insights_report)
    
    # 9. Full Comprehensive Analysis
    print("\n" + "=" * 80)
    print("9. FULL COMPREHENSIVE ANALYSIS")
    print("=" * 80)
    
    print("\nRunning complete analysis pipeline...")
    print("-" * 80)
    
    dataset_profile = {
        "shape": data.shape,
        "columns": {col: {"data_type": "numeric" if data[col].dtype in ['int64', 'float64'] else "categorical"} 
                   for col in data.columns},
        "data_quality": {
            "total_missing": data.isna().sum().sum(),
            "missing_percentage": (data.isna().sum().sum() / (data.shape[0] * data.shape[1])) * 100
        }
    }
    
    comprehensive_results = await eda_agent.perform_comprehensive_analysis(data, dataset_profile)
    
    print(f"\nAnalysis Summary:")
    print(f"  - Variables analyzed: {comprehensive_results['summary']['variables_analyzed']}")
    print(f"  - Narratives generated: {comprehensive_results['summary']['narratives_generated']}")
    print(f"  - Insights generated: {comprehensive_results['summary']['insights_generated']}")
    print(f"  - Significant correlations: {comprehensive_results['summary']['correlation_pairs_found']}")
    
    # Save results
    output_dir = Path("reports/demo_output")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Save narratives
    narratives_file = output_dir / "narratives.txt"
    with open(narratives_file, 'w', encoding='utf-8') as f:
        for title, narrative in comprehensive_results['narratives'].items():
            f.write(f"\n{'=' * 80}\n")
            f.write(f"{title.upper()}\n")
            f.write(f"{'=' * 80}\n\n")
            f.write(narrative)
            f.write("\n\n")
    
    print(f"\n✓ Narratives saved to: {narratives_file}")
    
    # Save insights
    insights_file = output_dir / "insights.json"
    with open(insights_file, 'w', encoding='utf-8') as f:
        json.dump(comprehensive_results['intelligent_insights'], f, indent=2)
    
    print(f"✓ Insights saved to: {insights_file}")
    
    # Save statistical results
    stats_file = output_dir / "statistics.json"
    # Convert numpy types to native Python types for JSON serialization
    def convert_to_serializable(obj):
        if isinstance(obj, dict):
            return {k: convert_to_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_to_serializable(item) for item in obj]
        elif isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        else:
            return obj
    
    serializable_stats = convert_to_serializable({
        "comprehensive_stats": comprehensive_results['comprehensive_stats'],
        "normality_tests": comprehensive_results['normality_tests'],
        "outlier_analysis": comprehensive_results['outlier_analysis']
    })
    
    with open(stats_file, 'w', encoding='utf-8') as f:
        json.dump(serializable_stats, f, indent=2)
    
    print(f"✓ Statistics saved to: {stats_file}")
    
    print("\n" + "=" * 80)
    print("DEMONSTRATION COMPLETED SUCCESSFULLY")
    print("=" * 80)
    print(f"\nAll results have been saved to: {output_dir}")
    print()


if __name__ == "__main__":
    asyncio.run(demo_comprehensive_analysis())
