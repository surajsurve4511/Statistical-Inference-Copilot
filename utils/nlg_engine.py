"""
Natural Language Generation for Statistical Results
Converts statistical computations into human-readable narratives
with context-aware explanations and insights
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
import re

from utils.logger import get_logger

logger = get_logger(__name__)


class StatisticalNarrativeGenerator:
    """Generate natural language explanations for statistical results"""
    
    def __init__(self):
        self.templates = self._initialize_templates()
        logger.info("Statistical Narrative Generator initialized")
    
    def _initialize_templates(self) -> Dict[str, Any]:
        """Initialize narrative templates"""
        return {
            "descriptive_intro": [
                "Let's explore the characteristics of {variable}.",
                "Here's what we discovered about {variable}:",
                "Analysis of {variable} reveals the following insights:"
            ],
            "sample_size": [
                "The analysis includes {n} observations",
                "We examined {n} data points",
                "Our dataset contains {n} valid measurements"
            ],
            "central_tendency": {
                "mean_median_close": "The mean ({mean:.2f}) and median ({median:.2f}) are very close, suggesting a symmetric distribution.",
                "mean_greater": "The mean ({mean:.2f}) is notably higher than the median ({median:.2f}), indicating a right-skewed distribution with some high values pulling the average up.",
                "median_greater": "The median ({median:.2f}) exceeds the mean ({mean:.2f}), suggesting a left-skewed distribution with some low values pulling the average down."
            },
            "dispersion": {
                "low_cv": "The data shows relatively low variability (CV = {cv:.1f}%), indicating consistent values across observations.",
                "moderate_cv": "There's moderate variability in the data (CV = {cv:.1f}%), showing reasonable spread around the mean.",
                "high_cv": "The data exhibits high variability (CV = {cv:.1f}%), suggesting substantial differences between observations."
            },
            "shape": {
                "symmetric": "The distribution is approximately symmetric (skewness = {skew:.2f}), with values evenly distributed around the center.",
                "right_skewed": "The distribution is right-skewed (skewness = {skew:.2f}), with a longer tail extending toward higher values.",
                "left_skewed": "The distribution is left-skewed (skewness = {skew:.2f}), with a longer tail extending toward lower values."
            }
        }
    
    def generate_comprehensive_narrative(self, 
                                        variable_name: str,
                                        stats: Dict[str, Any],
                                        context: Optional[str] = None) -> str:
        """
        Generate a comprehensive narrative for descriptive statistics
        
        Args:
            variable_name: Name of the variable
            stats: Dictionary of statistical results
            context: Optional context about the data
            
        Returns:
            Human-readable narrative
        """
        try:
            narrative_parts = []
            
            # Introduction
            intro = f"### Analysis of {variable_name}\n\n"
            if context:
                intro += f"{context}\n\n"
            narrative_parts.append(intro)
            
            # Sample size and data quality
            if "sample_size" in stats:
                n = stats["sample_size"]
                missing_pct = stats.get("missing_percentage", 0)
                
                quality_text = f"**Data Overview:** "
                if missing_pct > 0:
                    quality_text += f"This analysis is based on {n:,} valid observations. "
                    quality_text += f"Note that {missing_pct:.1f}% of the data was missing and excluded from the analysis.\n\n"
                else:
                    quality_text += f"This analysis is based on {n:,} complete observations with no missing values.\n\n"
                
                narrative_parts.append(quality_text)
            
            # Central tendency
            if "central_tendency" in stats:
                ct = stats["central_tendency"]
                mean = ct.get("mean", 0)
                median = ct.get("median", 0)
                
                ct_text = "**Central Tendency:** "
                
                # Determine relationship between mean and median
                diff_pct = abs((mean - median) / median * 100) if median != 0 else 0
                
                if diff_pct < 5:
                    ct_text += f"The average value is {mean:.2f}, which is nearly identical to the median of {median:.2f}. "
                    ct_text += "This suggests a symmetric distribution where most values cluster around the center. "
                elif mean > median:
                    ct_text += f"The average ({mean:.2f}) exceeds the median ({median:.2f}) by {diff_pct:.1f}%. "
                    ct_text += "This indicates the presence of some unusually high values that pull the average upward, "
                    ct_text += "while half the observations fall below the median value. "
                else:
                    ct_text += f"The median ({median:.2f}) is higher than the average ({mean:.2f}) by {diff_pct:.1f}%. "
                    ct_text += "This suggests some unusually low values are pulling the average down, "
                    ct_text += "while the typical value (median) is actually higher. "
                
                # Add trimmed mean context if available
                if "trimmed_mean_10" in ct:
                    trimmed = ct["trimmed_mean_10"]
                    ct_text += f"When we exclude the extreme 10% of values, the trimmed mean is {trimmed:.2f}, "
                    ct_text += f"which {'confirms' if abs((trimmed - median) / median * 100) < 5 else 'further illustrates'} "
                    ct_text += "the influence of outliers.\n\n"
                else:
                    ct_text += "\n\n"
                
                narrative_parts.append(ct_text)
            
            # Dispersion and spread
            if "dispersion" in stats:
                disp = stats["dispersion"]
                std = disp.get("std", 0)
                cv = disp.get("coefficient_of_variation", 0)
                iqr = disp.get("iqr", 0)
                range_val = disp.get("range", 0)
                
                disp_text = "**Variability:** "
                
                # Interpret coefficient of variation
                cv_pct = cv * 100
                if cv_pct < 15:
                    disp_text += f"The data shows low variability (CV = {cv_pct:.1f}%), meaning the values are quite consistent. "
                elif cv_pct < 30:
                    disp_text += f"There's moderate variability (CV = {cv_pct:.1f}%), showing reasonable spread in the data. "
                else:
                    disp_text += f"The data exhibits high variability (CV = {cv_pct:.1f}%), indicating substantial differences between observations. "
                
                disp_text += f"The standard deviation is {std:.2f}, which means about 68% of values typically fall within "
                disp_text += f"±{std:.2f} of the mean. "
                
                disp_text += f"The middle 50% of the data (interquartile range) spans {iqr:.2f} units, "
                disp_text += f"while the full range extends {range_val:.2f} units from minimum to maximum.\n\n"
                
                narrative_parts.append(disp_text)
            
            # Shape and distribution
            if "shape" in stats:
                shape = stats["shape"]
                skew = shape.get("skewness", 0)
                kurt = shape.get("kurtosis_excess", 0)
                
                shape_text = "**Distribution Shape:** "
                
                # Interpret skewness
                if abs(skew) < 0.5:
                    shape_text += f"The distribution is approximately symmetric (skewness = {skew:.2f}), "
                    shape_text += "with values fairly evenly distributed on both sides of the center. "
                elif skew > 0:
                    shape_text += f"The distribution is right-skewed (skewness = {skew:.2f}), "
                    shape_text += "meaning there's a long tail extending toward higher values. "
                    shape_text += "This is common when there's a natural lower boundary but potential for extreme high values. "
                else:
                    shape_text += f"The distribution is left-skewed (skewness = {skew:.2f}), "
                    shape_text += "with a tail extending toward lower values. "
                
                # Interpret kurtosis
                if abs(kurt) < 0.5:
                    shape_text += "The distribution has a normal-like peak and tail behavior. "
                elif kurt > 0:
                    shape_text += f"The distribution has heavier tails than normal (kurtosis = {kurt:.2f}), "
                    shape_text += "suggesting more extreme values than we'd expect from a normal distribution. "
                else:
                    shape_text += f"The distribution has lighter tails than normal (kurtosis = {kurt:.2f}), "
                    shape_text += "with fewer extreme values than expected. "
                
                shape_text += "\n\n"
                narrative_parts.append(shape_text)
            
            # Percentiles and extremes
            if "percentiles" in stats:
                perc = stats["percentiles"]
                
                perc_text = "**Key Percentiles:** "
                perc_text += f"The data ranges from a minimum of {perc['min']:.2f} to a maximum of {perc['max']:.2f}. "
                perc_text += f"A quarter of observations fall below {perc['q1']:.2f} (25th percentile), "
                perc_text += f"half fall below {perc['median']:.2f} (median), "
                perc_text += f"and three-quarters fall below {perc['q3']:.2f} (75th percentile). "
                
                if "p90" in perc:
                    perc_text += f"Only 10% of values exceed {perc['p90']:.2f}.\n\n"
                else:
                    perc_text += "\n\n"
                
                narrative_parts.append(perc_text)
            
            # Confidence intervals
            if "confidence_intervals" in stats and "mean_95ci" in stats["confidence_intervals"]:
                ci = stats["confidence_intervals"]["mean_95ci"]
                ci_text = "**Statistical Confidence:** "
                ci_text += f"We can be 95% confident that the true population mean lies between "
                ci_text += f"{ci['lower']:.2f} and {ci['upper']:.2f}. "
                ci_text += f"This confidence interval has a margin of error of ±{ci['margin_of_error']:.2f}.\n\n"
                narrative_parts.append(ci_text)
            
            return "".join(narrative_parts)
            
        except Exception as e:
            logger.error(f"Error generating narrative: {e}")
            return f"Error generating narrative for {variable_name}: {str(e)}"
    
    def generate_test_narrative(self, test_name: str, test_results: Dict[str, Any]) -> str:
        """
        Generate narrative for hypothesis test results
        
        Args:
            test_name: Name of the statistical test
            test_results: Dictionary containing test results
            
        Returns:
            Human-readable interpretation
        """
        try:
            narrative_parts = []
            
            # Test header
            narrative_parts.append(f"### {test_name}\n\n")
            
            # Sample information
            if "sample_sizes" in test_results:
                sizes = test_results["sample_sizes"]
                narrative_parts.append(f"**Sample Information:** ")
                narrative_parts.append(f"Group 1: n = {sizes.get('group1', 'N/A')}, ")
                narrative_parts.append(f"Group 2: n = {sizes.get('group2', 'N/A')}\n\n")
            
            # Descriptive comparison
            if "descriptive" in test_results:
                desc = test_results["descriptive"]
                narrative_parts.append("**Descriptive Comparison:**\n")
                
                if "group1" in desc and "group2" in desc:
                    g1_mean = desc["group1"].get("mean", 0)
                    g2_mean = desc["group2"].get("mean", 0)
                    diff = desc.get("mean_difference", g1_mean - g2_mean)
                    
                    narrative_parts.append(f"- Group 1: Mean = {g1_mean:.2f}, SD = {desc['group1'].get('std', 0):.2f}\n")
                    narrative_parts.append(f"- Group 2: Mean = {g2_mean:.2f}, SD = {desc['group2'].get('std', 0):.2f}\n")
                    narrative_parts.append(f"- Difference: {diff:.2f} ")
                    
                    pct_diff = (abs(diff) / abs(g2_mean) * 100) if g2_mean != 0 else 0
                    narrative_parts.append(f"({pct_diff:.1f}% difference)\n\n")
            
            # Assumptions
            if "assumptions" in test_results:
                assump = test_results["assumptions"]
                narrative_parts.append("**Assumption Checks:**\n")
                
                if "normality_group1" in assump:
                    norm1 = assump["normality_group1"]["is_normal"]
                    norm2 = assump["normality_group2"]["is_normal"]
                    
                    if norm1 and norm2:
                        narrative_parts.append("✓ Both groups show approximately normal distributions, "
                                             "supporting the use of parametric tests.\n")
                    else:
                        narrative_parts.append("✗ One or both groups deviate from normality, "
                                             "suggesting non-parametric alternatives may be more appropriate.\n")
                
                if "equal_variance" in assump:
                    eq_var = assump["equal_variance"]["are_equal"]
                    if eq_var:
                        narrative_parts.append("✓ The groups have approximately equal variances (homoscedasticity).\n")
                    else:
                        narrative_parts.append("✗ The groups have unequal variances (heteroscedasticity), "
                                             "Welch's correction should be applied.\n")
                
                narrative_parts.append("\n")
            
            # Test results
            if "tests" in test_results:
                tests = test_results["tests"]
                
                # Get the recommended test
                recommended = test_results.get("recommendation", "")
                if recommended:
                    narrative_parts.append(f"**Recommended Test:** {recommended}\n\n")
                
                # Report key test results
                for test_type, test_data in tests.items():
                    if "recommended" in recommended.lower() and test_type.lower() in recommended.lower():
                        narrative_parts.append(f"**{test_type.replace('_', ' ').title()} Results:**\n")
                        
                        stat = test_data.get("statistic", 0)
                        pval = test_data.get("p_value", 1)
                        sig = test_data.get("significant", False)
                        
                        narrative_parts.append(f"- Test statistic: {stat:.4f}\n")
                        narrative_parts.append(f"- P-value: {pval:.4f}\n")
                        
                        if sig:
                            narrative_parts.append(f"- **Result:** SIGNIFICANT (p < 0.05)\n")
                            narrative_parts.append(f"- **Interpretation:** {test_data.get('interpretation', 'Significant difference detected')}\n\n")
                        else:
                            narrative_parts.append(f"- **Result:** NOT SIGNIFICANT (p ≥ 0.05)\n")
                            narrative_parts.append(f"- **Interpretation:** {test_data.get('interpretation', 'No significant difference detected')}\n\n")
            
            # Effect sizes
            if "effect_sizes" in test_results:
                es = test_results["effect_sizes"]
                narrative_parts.append("**Effect Size:**\n")
                
                if "cohens_d" in es:
                    d = es["cohens_d"]
                    narrative_parts.append(f"Cohen's d = {d:.3f} ({es.get('interpretation', '')})\n")
                    
                    narrative_parts.append(self._interpret_effect_size_narrative(d))
                    narrative_parts.append("\n")
            
            # Conclusion
            narrative_parts.append("\n**Conclusion:**\n")
            if test_results.get("tests", {}).get(list(test_results.get("tests", {}).keys())[0], {}).get("significant", False):
                narrative_parts.append("The statistical analysis provides strong evidence of a meaningful difference between the groups. ")
                narrative_parts.append("This difference is unlikely to have occurred by chance alone. ")
            else:
                narrative_parts.append("The statistical analysis does not provide sufficient evidence to conclude that the groups differ significantly. ")
                narrative_parts.append("Any observed differences could reasonably be attributed to random variation. ")
            
            return "".join(narrative_parts)
            
        except Exception as e:
            logger.error(f"Error generating test narrative: {e}")
            return f"Error generating narrative for {test_name}: {str(e)}"
    
    def _interpret_effect_size_narrative(self, d: float) -> str:
        """Generate narrative interpretation of effect size"""
        abs_d = abs(d)
        
        if abs_d < 0.2:
            return ("This represents a negligible effect size, meaning the practical significance "
                   "of the difference is minimal, even if statistically significant.")
        elif abs_d < 0.5:
            return ("This represents a small effect size. While statistically detectable, "
                   "the practical difference between groups is modest.")
        elif abs_d < 0.8:
            return ("This represents a medium effect size, indicating a meaningful practical "
                   "difference that is noticeable in real-world contexts.")
        else:
            return ("This represents a large effect size, indicating a substantial and "
                   "practically important difference between groups.")
    
    def generate_correlation_narrative(self, var1: str, var2: str, 
                                       corr_results: Dict[str, Any]) -> str:
        """Generate narrative for correlation analysis"""
        try:
            narrative_parts = []
            
            narrative_parts.append(f"### Correlation Analysis: {var1} vs {var2}\n\n")
            
            if "pearson" in corr_results:
                r = corr_results["pearson"].get("coefficient", 0)
                pval = corr_results["pearson"].get("p_value", 1)
                
                # Direction and strength
                narrative_parts.append("**Relationship Characteristics:**\n")
                
                if abs(r) < 0.1:
                    strength = "negligible"
                elif abs(r) < 0.3:
                    strength = "weak"
                elif abs(r) < 0.5:
                    strength = "moderate"
                elif abs(r) < 0.7:
                    strength = "strong"
                else:
                    strength = "very strong"
                
                direction = "positive" if r > 0 else "negative"
                
                narrative_parts.append(f"There is a **{strength} {direction} correlation** (r = {r:.3f}) ")
                narrative_parts.append(f"between {var1} and {var2}. ")
                
                if direction == "positive":
                    narrative_parts.append(f"This means that as {var1} increases, {var2} tends to increase as well. ")
                else:
                    narrative_parts.append(f"This means that as {var1} increases, {var2} tends to decrease. ")
                
                # Statistical significance
                if pval < 0.001:
                    narrative_parts.append(f"This correlation is highly statistically significant (p < 0.001), ")
                    narrative_parts.append("meaning we can be very confident it's not due to chance.\n\n")
                elif pval < 0.05:
                    narrative_parts.append(f"This correlation is statistically significant (p = {pval:.3f}), ")
                    narrative_parts.append("providing good evidence that the relationship is real.\n\n")
                else:
                    narrative_parts.append(f"This correlation is not statistically significant (p = {pval:.3f}), ")
                    narrative_parts.append("so we cannot confidently say the relationship exists beyond chance variation.\n\n")
                
                # Shared variance
                r_squared = r ** 2
                narrative_parts.append(f"**Practical Interpretation:** ")
                narrative_parts.append(f"Approximately {r_squared*100:.1f}% of the variation in {var2} ")
                narrative_parts.append(f"can be explained by its linear relationship with {var1}. ")
                narrative_parts.append(f"The remaining {(1-r_squared)*100:.1f}% is due to other factors.\n\n")
            
            return "".join(narrative_parts)
            
        except Exception as e:
            logger.error(f"Error generating correlation narrative: {e}")
            return f"Error generating correlation narrative: {str(e)}"
    
    def generate_normality_narrative(self, variable: str, 
                                    normality_results: Dict[str, Any]) -> str:
        """Generate narrative for normality test results"""
        try:
            narrative_parts = []
            
            narrative_parts.append(f"### Normality Assessment: {variable}\n\n")
            
            if "overall_assessment" in normality_results:
                assessment = normality_results["overall_assessment"]
                passed = assessment.get("tests_passed", 0)
                total = assessment.get("total_tests", 0)
                conclusion = assessment.get("conclusion", "")
                
                narrative_parts.append("**Overall Assessment:**\n")
                narrative_parts.append(f"{passed} out of {total} normality tests ")
                narrative_parts.append(f"({assessment.get('percentage_passed', 0):.0f}%) ")
                narrative_parts.append(f"suggest the data follows a normal distribution.\n\n")
                
                if "likely normal" in conclusion.lower():
                    narrative_parts.append("**Conclusion:** The variable appears to be approximately normally distributed. ")
                    narrative_parts.append("This supports the use of parametric statistical methods that assume normality.\n\n")
                else:
                    narrative_parts.append("**Conclusion:** The variable shows significant departure from normality. ")
                    narrative_parts.append("Consider using non-parametric methods or data transformations.\n\n")
            
            # Individual test results
            if "tests" in normality_results:
                narrative_parts.append("**Individual Test Results:**\n")
                
                for test_name, test_data in normality_results["tests"].items():
                    formatted_name = test_name.replace("_", " ").title()
                    is_normal = test_data.get("is_normal", False)
                    pval = test_data.get("p_value", 1)
                    
                    status = "✓" if is_normal else "✗"
                    narrative_parts.append(f"{status} {formatted_name}: ")
                    narrative_parts.append(f"p = {pval:.4f} - {test_data.get('interpretation', '')}\n")
                
                narrative_parts.append("\n")
            
            return "".join(narrative_parts)
            
        except Exception as e:
            logger.error(f"Error generating normality narrative: {e}")
            return f"Error generating normality narrative: {str(e)}"
    
    def generate_outlier_narrative(self, variable: str, 
                                   outlier_results: Dict[str, Any]) -> str:
        """Generate narrative for outlier detection results"""
        try:
            narrative_parts = []
            
            narrative_parts.append(f"### Outlier Analysis: {variable}\n\n")
            
            if "summary" in outlier_results:
                summary = outlier_results["summary"]
                total_outliers = summary.get("total_unique_outliers", 0)
                pct = summary.get("percentage_of_data", 0)
                
                narrative_parts.append("**Overall Finding:**\n")
                
                if total_outliers == 0:
                    narrative_parts.append("No significant outliers were detected using standard methods. ")
                    narrative_parts.append("The data appears to be relatively consistent without extreme values.\n\n")
                elif pct < 5:
                    narrative_parts.append(f"A small number of potential outliers were detected ({total_outliers} observations, {pct:.1f}% of data). ")
                    narrative_parts.append("This is within the normal range and may represent genuine variation rather than errors.\n\n")
                elif pct < 10:
                    narrative_parts.append(f"A moderate number of outliers were identified ({total_outliers} observations, {pct:.1f}% of data). ")
                    narrative_parts.append("These should be investigated to determine if they represent genuine extreme values or data quality issues.\n\n")
                else:
                    narrative_parts.append(f"A substantial number of outliers were detected ({total_outliers} observations, {pct:.1f}% of data). ")
                    narrative_parts.append("This may indicate data quality issues, a heavy-tailed distribution, or multiple subpopulations in the data.\n\n")
            
            # Method-specific results
            if "methods" in outlier_results:
                narrative_parts.append("**Detection Methods:**\n")
                
                methods = outlier_results["methods"]
                
                if "z_score" in methods:
                    z_data = methods["z_score"]
                    narrative_parts.append(f"- **Z-score method:** {z_data['outlier_count']} outliers ")
                    narrative_parts.append(f"({z_data['outlier_percentage']:.1f}%) exceed 3 standard deviations from the mean.\n")
                
                if "iqr" in methods:
                    iqr_data = methods["iqr"]
                    narrative_parts.append(f"- **IQR method:** {iqr_data['outlier_count']} outliers ")
                    narrative_parts.append(f"({iqr_data['outlier_percentage']:.1f}%) fall outside the typical range ")
                    narrative_parts.append(f"[{iqr_data['lower_bound']:.2f}, {iqr_data['upper_bound']:.2f}].\n")
                
                if "modified_z_score" in methods:
                    mad_data = methods["modified_z_score"]
                    narrative_parts.append(f"- **Modified Z-score (robust):** {mad_data['outlier_count']} outliers ")
                    narrative_parts.append(f"({mad_data['outlier_percentage']:.1f}%) identified using median-based approach.\n")
                
                narrative_parts.append("\n")
            
            return "".join(narrative_parts)
            
        except Exception as e:
            logger.error(f"Error generating outlier narrative: {e}")
            return f"Error generating outlier narrative: {str(e)}"
    
    def generate_dataset_summary_narrative(self, dataset_profile: Dict[str, Any]) -> str:
        """Generate comprehensive narrative for entire dataset"""
        try:
            narrative_parts = []
            
            narrative_parts.append("# Dataset Summary and Insights\n\n")
            
            # Dataset overview
            if "shape" in dataset_profile:
                rows, cols = dataset_profile["shape"]
                narrative_parts.append(f"## Overview\n\n")
                narrative_parts.append(f"This dataset contains **{rows:,} observations** across **{cols} variables**. ")
            
            # Data types
            if "columns" in dataset_profile:
                columns = dataset_profile["columns"]
                numeric_cols = [c for c, info in columns.items() if info.get("data_type") == "numeric"]
                categorical_cols = [c for c, info in columns.items() if info.get("data_type") == "categorical"]
                
                narrative_parts.append(f"The variables include {len(numeric_cols)} numeric measurements ")
                narrative_parts.append(f"and {len(categorical_cols)} categorical groupings.\n\n")
            
            # Data quality
            if "data_quality" in dataset_profile:
                quality = dataset_profile["data_quality"]
                total_missing = quality.get("total_missing", 0)
                
                narrative_parts.append("## Data Quality\n\n")
                
                if total_missing == 0:
                    narrative_parts.append("**Excellent data quality:** The dataset is complete with no missing values. ")
                    narrative_parts.append("This provides a solid foundation for statistical analysis.\n\n")
                else:
                    missing_pct = quality.get("missing_percentage", 0)
                    if missing_pct < 5:
                        narrative_parts.append(f"**Good data quality:** Only {missing_pct:.1f}% of values are missing. ")
                        narrative_parts.append("This minimal missingness is unlikely to significantly impact analysis results.\n\n")
                    elif missing_pct < 20:
                        narrative_parts.append(f"**Moderate data quality:** {missing_pct:.1f}% of values are missing. ")
                        narrative_parts.append("Consider investigating patterns in missing data and their potential impact on analysis.\n\n")
                    else:
                        narrative_parts.append(f"**Data quality concern:** {missing_pct:.1f}% of values are missing. ")
                        narrative_parts.append("This substantial missingness requires careful handling through imputation or appropriate statistical methods.\n\n")
            
            return "".join(narrative_parts)
            
        except Exception as e:
            logger.error(f"Error generating dataset narrative: {e}")
            return f"Error generating dataset narrative: {str(e)}"
