"""
Intelligent Statistical Insight Generator
Automatically identifies patterns, anomalies, relationships, and actionable insights
from statistical analyses with natural language explanations
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import logging

from utils.logger import get_logger
from utils.statistical_engine import AdvancedStatisticalEngine
from utils.nlg_engine import StatisticalNarrativeGenerator

logger = get_logger(__name__)


class InsightType(Enum):
    """Types of insights that can be generated"""
    PATTERN = "pattern"
    ANOMALY = "anomaly"
    RELATIONSHIP = "relationship"
    TREND = "trend"
    DISTRIBUTION = "distribution"
    COMPARISON = "comparison"
    RECOMMENDATION = "recommendation"
    WARNING = "warning"


class InsightSeverity(Enum):
    """Severity levels for insights"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


@dataclass
class StatisticalInsight:
    """Represents a single statistical insight"""
    type: InsightType
    severity: InsightSeverity
    title: str
    description: str
    evidence: Dict[str, Any]
    recommendations: List[str]
    variables: List[str]
    confidence_score: float  # 0-1 scale


class IntelligentInsightGenerator:
    """Generate intelligent insights from statistical analyses"""
    
    def __init__(self):
        self.stat_engine = AdvancedStatisticalEngine()
        self.nlg_engine = StatisticalNarrativeGenerator()
        self.insights = []
        logger.info("Intelligent Insight Generator initialized")
    
    def analyze_and_generate_insights(self, data: pd.DataFrame) -> List[StatisticalInsight]:
        """
        Perform comprehensive analysis and generate insights
        
        Args:
            data: DataFrame to analyze
            
        Returns:
            List of generated insights
        """
        try:
            self.insights = []
            
            # Separate numeric and categorical columns
            numeric_cols = data.select_dtypes(include=[np.number]).columns.tolist()
            categorical_cols = data.select_dtypes(include=['object', 'category']).columns.tolist()
            
            logger.info(f"Analyzing {len(numeric_cols)} numeric and {len(categorical_cols)} categorical variables")
            
            # Generate insights for numeric variables
            for col in numeric_cols:
                self._analyze_numeric_variable(data[col], col)
            
            # Generate insights for categorical variables
            for col in categorical_cols:
                self._analyze_categorical_variable(data[col], col)
            
            # Generate insights for relationships
            if len(numeric_cols) >= 2:
                self._analyze_numeric_relationships(data[numeric_cols])
            
            # Generate insights for group comparisons
            if len(numeric_cols) >= 1 and len(categorical_cols) >= 1:
                self._analyze_group_comparisons(data, numeric_cols, categorical_cols)
            
            # Generate data quality insights
            self._analyze_data_quality(data)
            
            # Sort insights by severity and confidence
            self.insights.sort(key=lambda x: (
                -self._severity_to_numeric(x.severity),
                -x.confidence_score
            ))
            
            logger.info(f"Generated {len(self.insights)} insights")
            return self.insights
            
        except Exception as e:
            logger.error(f"Error generating insights: {e}")
            return []
    
    def _severity_to_numeric(self, severity: InsightSeverity) -> int:
        """Convert severity to numeric for sorting"""
        mapping = {
            InsightSeverity.CRITICAL: 5,
            InsightSeverity.HIGH: 4,
            InsightSeverity.MEDIUM: 3,
            InsightSeverity.LOW: 2,
            InsightSeverity.INFO: 1
        }
        return mapping.get(severity, 0)
    
    def _analyze_numeric_variable(self, series: pd.Series, var_name: str):
        """Analyze a single numeric variable and generate insights"""
        try:
            # Get comprehensive statistics
            stats = self.stat_engine.comprehensive_descriptive_stats(series)
            
            if "error" in stats:
                return
            
            # Check for high variability
            if "dispersion" in stats:
                cv = stats["dispersion"].get("coefficient_of_variation", 0)
                if cv > 0.5:  # CV > 50%
                    self.insights.append(StatisticalInsight(
                        type=InsightType.PATTERN,
                        severity=InsightSeverity.HIGH,
                        title=f"High Variability in {var_name}",
                        description=f"The variable '{var_name}' shows exceptionally high variability "
                                  f"(CV = {cv*100:.1f}%). This could indicate multiple sub-populations, "
                                  f"measurement inconsistencies, or a naturally heterogeneous phenomenon.",
                        evidence={
                            "coefficient_of_variation": cv,
                            "standard_deviation": stats["dispersion"]["std"],
                            "mean": stats["central_tendency"]["mean"]
                        },
                        recommendations=[
                            "Consider segmenting the data to identify subgroups",
                            "Investigate potential measurement or data collection issues",
                            "Consider log transformation if the distribution is right-skewed"
                        ],
                        variables=[var_name],
                        confidence_score=0.9
                    ))
            
            # Check for skewness
            if "shape" in stats:
                skew = stats["shape"].get("skewness", 0)
                if abs(skew) > 1:
                    direction = "right" if skew > 0 else "left"
                    self.insights.append(StatisticalInsight(
                        type=InsightType.DISTRIBUTION,
                        severity=InsightSeverity.MEDIUM,
                        title=f"Highly Skewed Distribution: {var_name}",
                        description=f"The variable '{var_name}' shows strong {direction}-skewness "
                                  f"(skewness = {skew:.2f}). This suggests the mean may not be "
                                  f"representative of typical values, and parametric tests may be inappropriate.",
                        evidence={
                            "skewness": skew,
                            "mean": stats["central_tendency"]["mean"],
                            "median": stats["central_tendency"]["median"]
                        },
                        recommendations=[
                            "Use median instead of mean for central tendency",
                            "Consider log or square root transformation" if skew > 0 else "Consider reflection and transformation",
                            "Use non-parametric statistical methods"
                        ],
                        variables=[var_name],
                        confidence_score=0.85
                    ))
            
            # Check for outliers
            outlier_results = self.stat_engine.comprehensive_outlier_detection(series)
            if "summary" in outlier_results:
                outlier_pct = outlier_results["summary"].get("percentage_of_data", 0)
                if outlier_pct > 10:
                    self.insights.append(StatisticalInsight(
                        type=InsightType.ANOMALY,
                        severity=InsightSeverity.HIGH,
                        title=f"Substantial Outliers Detected: {var_name}",
                        description=f"A large proportion ({outlier_pct:.1f}%) of '{var_name}' values "
                                  f"are identified as potential outliers. This may indicate data quality "
                                  f"issues, multiple populations, or a heavy-tailed distribution.",
                        evidence=outlier_results["summary"],
                        recommendations=[
                            "Investigate outliers for data entry errors",
                            "Consider robust statistical methods",
                            "Analyze outliers separately as a distinct subgroup",
                            "Use winsorization to limit extreme values"
                        ],
                        variables=[var_name],
                        confidence_score=0.8
                    ))
                elif outlier_pct > 5:
                    self.insights.append(StatisticalInsight(
                        type=InsightType.ANOMALY,
                        severity=InsightSeverity.MEDIUM,
                        title=f"Moderate Outliers Present: {var_name}",
                        description=f"Several outliers ({outlier_pct:.1f}%) detected in '{var_name}'. "
                                  f"While not excessive, these should be examined for validity.",
                        evidence=outlier_results["summary"],
                        recommendations=[
                            "Review outlier cases individually",
                            "Consider sensitivity analysis with and without outliers"
                        ],
                        variables=[var_name],
                        confidence_score=0.7
                    ))
            
            # Check for missing data
            missing_pct = stats.get("missing_percentage", 0)
            if missing_pct > 20:
                self.insights.append(StatisticalInsight(
                    type=InsightType.WARNING,
                    severity=InsightSeverity.CRITICAL,
                    title=f"High Missing Data Rate: {var_name}",
                    description=f"The variable '{var_name}' has {missing_pct:.1f}% missing values. "
                              f"This substantial missingness can seriously bias analysis results.",
                    evidence={
                        "missing_count": stats["missing_count"],
                        "missing_percentage": missing_pct
                    },
                    recommendations=[
                        "Investigate patterns in missing data (MCAR, MAR, MNAR)",
                        "Consider multiple imputation techniques",
                        "Evaluate whether this variable should be excluded from analysis",
                        "Check if missingness is related to other variables"
                    ],
                    variables=[var_name],
                    confidence_score=0.95
                ))
            elif missing_pct > 5:
                self.insights.append(StatisticalInsight(
                    type=InsightType.WARNING,
                    severity=InsightSeverity.MEDIUM,
                    title=f"Moderate Missing Data: {var_name}",
                    description=f"The variable '{var_name}' has {missing_pct:.1f}% missing values.",
                    evidence={
                        "missing_count": stats["missing_count"],
                        "missing_percentage": missing_pct
                    },
                    recommendations=[
                        "Consider imputation methods if needed",
                        "Use complete case analysis if missingness is random"
                    ],
                    variables=[var_name],
                    confidence_score=0.8
                ))
            
            # Check normality and provide insights
            normality_results = self.stat_engine.comprehensive_normality_tests(series.dropna())
            if "overall_assessment" in normality_results:
                assessment = normality_results["overall_assessment"]
                if "not normal" in assessment.get("conclusion", "").lower():
                    self.insights.append(StatisticalInsight(
                        type=InsightType.DISTRIBUTION,
                        severity=InsightSeverity.MEDIUM,
                        title=f"Non-Normal Distribution: {var_name}",
                        description=f"The variable '{var_name}' significantly deviates from a normal distribution "
                                  f"({assessment['tests_passed']}/{assessment['total_tests']} tests passed). "
                                  f"This affects the choice of appropriate statistical methods.",
                        evidence=assessment,
                        recommendations=[
                            "Use non-parametric statistical tests",
                            "Consider transformations (log, square root, Box-Cox)",
                            "Use robust statistical methods",
                            "Report median and IQR instead of mean and SD"
                        ],
                        variables=[var_name],
                        confidence_score=0.85
                    ))
            
        except Exception as e:
            logger.error(f"Error analyzing numeric variable {var_name}: {e}")
    
    def _analyze_categorical_variable(self, series: pd.Series, var_name: str):
        """Analyze a single categorical variable"""
        try:
            # Get value counts
            value_counts = series.value_counts()
            n_categories = len(value_counts)
            total_count = len(series)
            missing_count = series.isna().sum()
            
            # Check for high cardinality
            if n_categories > total_count * 0.5:
                self.insights.append(StatisticalInsight(
                    type=InsightType.WARNING,
                    severity=InsightSeverity.HIGH,
                    title=f"High Cardinality: {var_name}",
                    description=f"The categorical variable '{var_name}' has {n_categories} unique categories "
                              f"out of {total_count} observations. This high cardinality may indicate "
                              f"the variable should be treated differently or contains unique identifiers.",
                    evidence={
                        "n_categories": n_categories,
                        "total_observations": total_count,
                        "cardinality_ratio": n_categories / total_count
                    },
                    recommendations=[
                        "Consider if this is actually an ID variable rather than a category",
                        "Group rare categories into 'Other' if appropriate",
                        "Consider dropping this variable if it's a unique identifier"
                    ],
                    variables=[var_name],
                    confidence_score=0.9
                ))
            
            # Check for imbalanced categories
            max_pct = (value_counts.iloc[0] / total_count) * 100
            if max_pct > 90:
                self.insights.append(StatisticalInsight(
                    type=InsightType.PATTERN,
                    severity=InsightSeverity.MEDIUM,
                    title=f"Highly Imbalanced Categories: {var_name}",
                    description=f"The variable '{var_name}' is severely imbalanced, with the most common "
                              f"category representing {max_pct:.1f}% of observations. This limits the "
                              f"ability to detect differences between groups.",
                    evidence={
                        "dominant_category": value_counts.index[0],
                        "dominant_percentage": max_pct,
                        "value_counts": value_counts.to_dict()
                    },
                    recommendations=[
                        "Consider whether this variable adds analytical value",
                        "Use stratified sampling if building predictive models",
                        "Be cautious with statistical tests due to low power for rare categories"
                    ],
                    variables=[var_name],
                    confidence_score=0.85
                ))
            
            # Check for too many categories for effective analysis
            if 10 < n_categories < total_count * 0.3:
                self.insights.append(StatisticalInsight(
                    type=InsightType.RECOMMENDATION,
                    severity=InsightSeverity.LOW,
                    title=f"Many Categories: {var_name}",
                    description=f"The variable '{var_name}' has {n_categories} categories, which may "
                              f"complicate analysis and interpretation.",
                    evidence={
                        "n_categories": n_categories,
                        "value_counts": value_counts.head(10).to_dict()
                    },
                    recommendations=[
                        "Consider grouping similar categories",
                        "Focus analysis on the most frequent categories",
                        "Use hierarchical grouping if natural categories exist"
                    ],
                    variables=[var_name],
                    confidence_score=0.6
                ))
            
        except Exception as e:
            logger.error(f"Error analyzing categorical variable {var_name}: {e}")
    
    def _analyze_numeric_relationships(self, data: pd.DataFrame):
        """Analyze relationships between numeric variables"""
        try:
            # Perform correlation analysis
            corr_results = self.stat_engine.correlation_analysis(data)
            
            if "correlations" in corr_results and "pearson" in corr_results["correlations"]:
                sig_corrs = corr_results["correlations"]["pearson"].get("significant_pairs", [])
                
                # Report strong correlations
                for corr_info in sig_corrs:
                    if abs(corr_info["correlation"]) > 0.7:
                        self.insights.append(StatisticalInsight(
                            type=InsightType.RELATIONSHIP,
                            severity=InsightSeverity.HIGH,
                            title=f"Strong Correlation: {corr_info['variable1']} & {corr_info['variable2']}",
                            description=f"A {corr_info['strength']} correlation (r = {corr_info['correlation']:.3f}) "
                                      f"exists between '{corr_info['variable1']}' and '{corr_info['variable2']}'. "
                                      f"This strong relationship suggests potential redundancy or causal connection.",
                            evidence=corr_info,
                            recommendations=[
                                "Consider using only one of these variables in multivariate analysis",
                                "Investigate potential causal relationships",
                                "Check for multicollinearity if using in regression"
                            ],
                            variables=[corr_info['variable1'], corr_info['variable2']],
                            confidence_score=0.9
                        ))
                    elif abs(corr_info["correlation"]) > 0.5:
                        self.insights.append(StatisticalInsight(
                            type=InsightType.RELATIONSHIP,
                            severity=InsightSeverity.MEDIUM,
                            title=f"Moderate Correlation: {corr_info['variable1']} & {corr_info['variable2']}",
                            description=f"A {corr_info['strength']} correlation (r = {corr_info['correlation']:.3f}) "
                                      f"was found between '{corr_info['variable1']}' and '{corr_info['variable2']}'.",
                            evidence=corr_info,
                            recommendations=[
                                "This relationship may be meaningful for analysis",
                                "Consider both variables in exploratory analysis"
                            ],
                            variables=[corr_info['variable1'], corr_info['variable2']],
                            confidence_score=0.75
                        ))
            
        except Exception as e:
            logger.error(f"Error analyzing numeric relationships: {e}")
    
    def _analyze_group_comparisons(self, data: pd.DataFrame, 
                                   numeric_cols: List[str], 
                                   categorical_cols: List[str]):
        """Analyze comparisons between groups"""
        try:
            # Focus on binary categorical variables for clearer insights
            for cat_col in categorical_cols[:3]:  # Limit to first 3 categorical
                unique_vals = data[cat_col].dropna().unique()
                
                if len(unique_vals) == 2:  # Binary variable
                    for num_col in numeric_cols[:3]:  # Limit to first 3 numeric
                        groups = [data[data[cat_col] == val][num_col].dropna() for val in unique_vals]
                        
                        if all(len(g) > 2 for g in groups):
                            test_results = self.stat_engine.comprehensive_two_sample_test(
                                groups[0], groups[1], paired=False
                            )
                            
                            # Check if difference is significant
                            if test_results.get("tests", {}).get("welch_t_test", {}).get("significant", False):
                                effect_size = test_results.get("effect_sizes", {})
                                cohens_d = abs(effect_size.get("cohens_d", 0))
                                
                                if cohens_d > 0.8:
                                    severity = InsightSeverity.HIGH
                                elif cohens_d > 0.5:
                                    severity = InsightSeverity.MEDIUM
                                else:
                                    severity = InsightSeverity.LOW
                                
                                self.insights.append(StatisticalInsight(
                                    type=InsightType.COMPARISON,
                                    severity=severity,
                                    title=f"Significant Difference: {num_col} by {cat_col}",
                                    description=f"The groups in '{cat_col}' show a statistically significant "
                                              f"difference in '{num_col}' ({effect_size.get('interpretation', '')}). "
                                              f"Group '{unique_vals[0]}' (M = {groups[0].mean():.2f}) vs "
                                              f"Group '{unique_vals[1]}' (M = {groups[1].mean():.2f}).",
                                    evidence={
                                        "mean_difference": test_results["descriptive"]["mean_difference"],
                                        "effect_size": effect_size,
                                        "test_results": test_results.get("tests", {})
                                    },
                                    recommendations=[
                                        f"Consider '{cat_col}' as an important grouping variable in your analysis",
                                        "Investigate what factors might explain this group difference",
                                        f"Report separate statistics for each level of '{cat_col}'"
                                    ],
                                    variables=[num_col, cat_col],
                                    confidence_score=0.85
                                ))
            
        except Exception as e:
            logger.error(f"Error analyzing group comparisons: {e}")
    
    def _analyze_data_quality(self, data: pd.DataFrame):
        """Analyze overall data quality and generate insights"""
        try:
            total_cells = data.shape[0] * data.shape[1]
            missing_cells = data.isna().sum().sum()
            missing_pct = (missing_cells / total_cells) * 100
            
            if missing_pct > 20:
                self.insights.append(StatisticalInsight(
                    type=InsightType.WARNING,
                    severity=InsightSeverity.CRITICAL,
                    title="Overall Data Quality Concern",
                    description=f"The dataset has {missing_pct:.1f}% missing values overall. "
                              f"This substantial missingness requires careful consideration.",
                    evidence={
                        "total_cells": total_cells,
                        "missing_cells": missing_cells,
                        "missing_percentage": missing_pct
                    },
                    recommendations=[
                        "Investigate patterns and mechanisms of missingness",
                        "Consider multiple imputation methods",
                        "Document missingness patterns in any reports",
                        "Evaluate whether data collection processes can be improved"
                    ],
                    variables=["_overall_"],
                    confidence_score=0.95
                ))
            elif missing_pct > 5:
                self.insights.append(StatisticalInsight(
                    type=InsightType.WARNING,
                    severity=InsightSeverity.MEDIUM,
                    title="Moderate Missing Data",
                    description=f"The dataset has {missing_pct:.1f}% missing values overall.",
                    evidence={
                        "missing_percentage": missing_pct
                    },
                    recommendations=[
                        "Consider imputation for important analyses",
                        "Report sensitivity analyses with complete cases"
                    ],
                    variables=["_overall_"],
                    confidence_score=0.8
                ))
            else:
                self.insights.append(StatisticalInsight(
                    type=InsightType.PATTERN,
                    severity=InsightSeverity.INFO,
                    title="Good Data Quality",
                    description=f"The dataset has excellent completeness with only {missing_pct:.1f}% missing values.",
                    evidence={"missing_percentage": missing_pct},
                    recommendations=["Data is suitable for most analyses without imputation"],
                    variables=["_overall_"],
                    confidence_score=0.9
                ))
            
        except Exception as e:
            logger.error(f"Error analyzing data quality: {e}")
    
    def format_insights_for_report(self, insights: Optional[List[StatisticalInsight]] = None) -> str:
        """Format insights into a readable report"""
        if insights is None:
            insights = self.insights
        
        if not insights:
            return "No insights generated."
        
        report_parts = []
        report_parts.append("# Key Statistical Insights\n\n")
        report_parts.append("This report highlights important patterns, relationships, and recommendations "
                          "identified through comprehensive statistical analysis.\n\n")
        
        # Group by severity
        by_severity = {}
        for insight in insights:
            severity = insight.severity.value
            if severity not in by_severity:
                by_severity[severity] = []
            by_severity[severity].append(insight)
        
        # Report in order of severity
        severity_order = ["critical", "high", "medium", "low", "info"]
        severity_icons = {
            "critical": "🔴",
            "high": "🟠",
            "medium": "🟡",
            "low": "🔵",
            "info": "ℹ️"
        }
        
        for sev in severity_order:
            if sev in by_severity:
                report_parts.append(f"\n## {severity_icons[sev]} {sev.upper()} Priority Insights\n\n")
                
                for i, insight in enumerate(by_severity[sev], 1):
                    report_parts.append(f"### {i}. {insight.title}\n\n")
                    report_parts.append(f"**Type:** {insight.type.value.title()}  \n")
                    report_parts.append(f"**Variables:** {', '.join(insight.variables)}  \n")
                    report_parts.append(f"**Confidence:** {insight.confidence_score*100:.0f}%\n\n")
                    report_parts.append(f"{insight.description}\n\n")
                    
                    if insight.recommendations:
                        report_parts.append("**Recommendations:**\n")
                        for rec in insight.recommendations:
                            report_parts.append(f"- {rec}\n")
                        report_parts.append("\n")
        
        return "".join(report_parts)
