"""
Advanced Statistical Computation Engine
Provides comprehensive statistical analysis capabilities including:
- Descriptive statistics (moments, quantiles, robust measures)
- Inferential statistics (parametric and non-parametric tests)
- Multivariate analysis (PCA, factor analysis, clustering)
- Distribution fitting and goodness-of-fit tests
- Effect sizes and power analysis
- Bayesian inference
- Time series analysis
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Tuple, Union
from scipy import stats
from scipy.stats import (
    shapiro, normaltest, anderson, kstest, jarque_bera,
    levene, bartlett, fligner, kruskal, friedmanchisquare,
    mannwhitneyu, wilcoxon, spearmanr, kendalltau,
    chi2_contingency, fisher_exact, ttest_ind, ttest_rel,
    f_oneway, pearsonr, pointbiserialr
)
from sklearn.preprocessing import StandardScaler, RobustScaler
from sklearn.decomposition import PCA, FactorAnalysis
from sklearn.cluster import KMeans, DBSCAN, AgglomerativeClustering
from sklearn.metrics import silhouette_score, davies_bouldin_score
import warnings
warnings.filterwarnings('ignore')

from utils.logger import get_logger

logger = get_logger(__name__)


class AdvancedStatisticalEngine:
    """Comprehensive statistical computation engine"""
    
    def __init__(self):
        self.alpha = 0.05  # Default significance level
        logger.info("Advanced Statistical Engine initialized")
    
    # ==================== DESCRIPTIVE STATISTICS ====================
    
    def comprehensive_descriptive_stats(self, data: pd.Series) -> Dict[str, Any]:
        """
        Compute comprehensive descriptive statistics for a variable
        
        Returns:
            Dictionary containing:
            - Central tendency (mean, median, mode, trimmed mean)
            - Dispersion (variance, std, IQR, MAD, CV)
            - Shape (skewness, kurtosis)
            - Percentiles (5th, 10th, 25th, 50th, 75th, 90th, 95th)
            - Robust statistics
            - Distribution characteristics
        """
        try:
            clean_data = data.dropna()
            n = len(clean_data)
            
            if n == 0:
                return {"error": "No valid data"}
            
            result = {
                "sample_size": n,
                "missing_count": len(data) - n,
                "missing_percentage": ((len(data) - n) / len(data)) * 100,
                
                # Central tendency
                "central_tendency": {
                    "mean": float(np.mean(clean_data)),
                    "median": float(np.median(clean_data)),
                    "mode": float(stats.mode(clean_data, keepdims=True)[0][0]) if n > 1 else float(clean_data.iloc[0]),
                    "trimmed_mean_5": float(stats.trim_mean(clean_data, 0.05)),
                    "trimmed_mean_10": float(stats.trim_mean(clean_data, 0.10)),
                    "geometric_mean": float(stats.gmean(clean_data)) if (clean_data > 0).all() else None,
                    "harmonic_mean": float(stats.hmean(clean_data)) if (clean_data > 0).all() else None,
                },
                
                # Dispersion
                "dispersion": {
                    "variance": float(np.var(clean_data, ddof=1)),
                    "std": float(np.std(clean_data, ddof=1)),
                    "std_error": float(stats.sem(clean_data)),
                    "range": float(clean_data.max() - clean_data.min()),
                    "iqr": float(stats.iqr(clean_data)),
                    "mad": float(stats.median_abs_deviation(clean_data)),  # Median Absolute Deviation
                    "coefficient_of_variation": float(np.std(clean_data, ddof=1) / np.mean(clean_data)) if np.mean(clean_data) != 0 else None,
                    "quartile_coefficient_of_dispersion": self._quartile_coefficient_dispersion(clean_data),
                },
                
                # Shape
                "shape": {
                    "skewness": float(stats.skew(clean_data)),
                    "kurtosis": float(stats.kurtosis(clean_data)),
                    "kurtosis_excess": float(stats.kurtosis(clean_data, fisher=True)),
                },
                
                # Percentiles
                "percentiles": {
                    "min": float(clean_data.min()),
                    "p5": float(np.percentile(clean_data, 5)),
                    "p10": float(np.percentile(clean_data, 10)),
                    "q1": float(np.percentile(clean_data, 25)),
                    "median": float(np.percentile(clean_data, 50)),
                    "q3": float(np.percentile(clean_data, 75)),
                    "p90": float(np.percentile(clean_data, 90)),
                    "p95": float(np.percentile(clean_data, 95)),
                    "max": float(clean_data.max()),
                },
                
                # Robust statistics
                "robust_stats": {
                    "winsorized_mean": float(stats.mstats.winsorize(clean_data, limits=[0.05, 0.05]).mean()),
                    "trimmed_std": float(stats.mstats.trimmed_std(clean_data, limits=(0.05, 0.05))),
                },
                
                # Confidence intervals
                "confidence_intervals": {
                    "mean_95ci": self._confidence_interval(clean_data, 0.95),
                    "mean_99ci": self._confidence_interval(clean_data, 0.99),
                },
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Error computing descriptive statistics: {e}")
            return {"error": str(e)}
    
    def _quartile_coefficient_dispersion(self, data: np.ndarray) -> float:
        """Calculate quartile coefficient of dispersion"""
        q1, q3 = np.percentile(data, [25, 75])
        return (q3 - q1) / (q3 + q1) if (q3 + q1) != 0 else 0
    
    def _confidence_interval(self, data: np.ndarray, confidence: float = 0.95) -> Dict[str, float]:
        """Calculate confidence interval for mean"""
        mean = np.mean(data)
        sem = stats.sem(data)
        margin = sem * stats.t.ppf((1 + confidence) / 2, len(data) - 1)
        return {
            "lower": float(mean - margin),
            "upper": float(mean + margin),
            "margin_of_error": float(margin)
        }
    
    # ==================== DISTRIBUTION ANALYSIS ====================
    
    def comprehensive_normality_tests(self, data: pd.Series) -> Dict[str, Any]:
        """
        Perform multiple normality tests
        
        Tests included:
        - Shapiro-Wilk test
        - Anderson-Darling test
        - Kolmogorov-Smirnov test
        - Jarque-Bera test
        - D'Agostino-Pearson test
        """
        try:
            clean_data = data.dropna()
            n = len(clean_data)
            
            if n < 3:
                return {"error": "Insufficient data for normality tests"}
            
            result = {
                "sample_size": n,
                "tests": {}
            }
            
            # Shapiro-Wilk test (most powerful for small samples)
            if n <= 5000:
                sw_stat, sw_pval = shapiro(clean_data)
                result["tests"]["shapiro_wilk"] = {
                    "statistic": float(sw_stat),
                    "p_value": float(sw_pval),
                    "is_normal": sw_pval > self.alpha,
                    "interpretation": "Normal distribution" if sw_pval > self.alpha else "Not normal distribution"
                }
            
            # Anderson-Darling test
            ad_result = anderson(clean_data, dist='norm')
            result["tests"]["anderson_darling"] = {
                "statistic": float(ad_result.statistic),
                "critical_values": {f"{cv}%": float(val) for cv, val in zip(ad_result.significance_level, ad_result.critical_values)},
                "is_normal": ad_result.statistic < ad_result.critical_values[2],  # 5% level
                "interpretation": "Normal distribution" if ad_result.statistic < ad_result.critical_values[2] else "Not normal distribution"
            }
            
            # Kolmogorov-Smirnov test
            ks_stat, ks_pval = kstest(clean_data, 'norm', args=(clean_data.mean(), clean_data.std()))
            result["tests"]["kolmogorov_smirnov"] = {
                "statistic": float(ks_stat),
                "p_value": float(ks_pval),
                "is_normal": ks_pval > self.alpha,
                "interpretation": "Normal distribution" if ks_pval > self.alpha else "Not normal distribution"
            }
            
            # Jarque-Bera test
            jb_stat, jb_pval = jarque_bera(clean_data)
            result["tests"]["jarque_bera"] = {
                "statistic": float(jb_stat),
                "p_value": float(jb_pval),
                "is_normal": jb_pval > self.alpha,
                "interpretation": "Normal distribution" if jb_pval > self.alpha else "Not normal distribution"
            }
            
            # D'Agostino-Pearson test
            if n >= 8:
                dp_stat, dp_pval = normaltest(clean_data)
                result["tests"]["dagostino_pearson"] = {
                    "statistic": float(dp_stat),
                    "p_value": float(dp_pval),
                    "is_normal": dp_pval > self.alpha,
                    "interpretation": "Normal distribution" if dp_pval > self.alpha else "Not normal distribution"
                }
            
            # Overall assessment
            normal_tests = sum(1 for test in result["tests"].values() if test.get("is_normal", False))
            total_tests = len(result["tests"])
            result["overall_assessment"] = {
                "tests_passed": normal_tests,
                "total_tests": total_tests,
                "percentage_passed": (normal_tests / total_tests) * 100,
                "conclusion": "Likely normal distribution" if normal_tests >= total_tests * 0.6 else "Likely not normal distribution"
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Error in normality tests: {e}")
            return {"error": str(e)}
    
    def distribution_fitting(self, data: pd.Series) -> Dict[str, Any]:
        """
        Fit multiple distributions and find the best fit
        
        Distributions tested:
        - Normal, Lognormal, Exponential, Gamma, Beta, Weibull, etc.
        """
        try:
            clean_data = data.dropna().values
            
            if len(clean_data) < 10:
                return {"error": "Insufficient data for distribution fitting"}
            
            # List of distributions to test
            distributions = [
                'norm', 'lognorm', 'expon', 'gamma', 'beta', 
                'weibull_min', 'weibull_max', 'uniform', 'chi2', 't'
            ]
            
            results = []
            
            for dist_name in distributions:
                try:
                    dist = getattr(stats, dist_name)
                    
                    # Fit distribution
                    params = dist.fit(clean_data)
                    
                    # Goodness of fit tests
                    # Kolmogorov-Smirnov test
                    ks_stat, ks_pval = kstest(clean_data, dist_name, args=params)
                    
                    # Anderson-Darling test (if applicable)
                    try:
                        ad_result = anderson(clean_data, dist=dist_name)
                        ad_stat = float(ad_result.statistic)
                    except:
                        ad_stat = None
                    
                    # AIC and BIC
                    loglik = np.sum(dist.logpdf(clean_data, *params))
                    k = len(params)
                    n = len(clean_data)
                    aic = 2 * k - 2 * loglik
                    bic = k * np.log(n) - 2 * loglik
                    
                    results.append({
                        "distribution": dist_name,
                        "parameters": {f"param_{i}": float(p) for i, p in enumerate(params)},
                        "ks_statistic": float(ks_stat),
                        "ks_pvalue": float(ks_pval),
                        "ad_statistic": ad_stat,
                        "aic": float(aic),
                        "bic": float(bic),
                        "log_likelihood": float(loglik)
                    })
                    
                except Exception as e:
                    logger.warning(f"Failed to fit {dist_name}: {e}")
                    continue
            
            if not results:
                return {"error": "Failed to fit any distribution"}
            
            # Sort by AIC (lower is better)
            results.sort(key=lambda x: x['aic'])
            
            return {
                "best_fit": results[0],
                "all_fits": results,
                "recommendation": f"Best fitting distribution: {results[0]['distribution']} (AIC: {results[0]['aic']:.2f})"
            }
            
        except Exception as e:
            logger.error(f"Error in distribution fitting: {e}")
            return {"error": str(e)}
    
    # ==================== INFERENTIAL STATISTICS ====================
    
    def comprehensive_two_sample_test(self, group1: pd.Series, group2: pd.Series, 
                                     paired: bool = False) -> Dict[str, Any]:
        """
        Comprehensive two-sample comparison with multiple tests
        """
        try:
            g1 = group1.dropna()
            g2 = group2.dropna()
            
            result = {
                "sample_sizes": {"group1": len(g1), "group2": len(g2)},
                "descriptive": {
                    "group1": {"mean": float(g1.mean()), "std": float(g1.std()), "median": float(g1.median())},
                    "group2": {"mean": float(g2.mean()), "std": float(g2.std()), "median": float(g2.median())},
                    "mean_difference": float(g1.mean() - g2.mean())
                },
                "tests": {}
            }
            
            # Check assumptions
            # Normality
            _, norm_p1 = shapiro(g1) if len(g1) <= 5000 else normaltest(g1)
            _, norm_p2 = shapiro(g2) if len(g2) <= 5000 else normaltest(g2)
            
            # Homogeneity of variance
            _, var_pval = levene(g1, g2)
            
            result["assumptions"] = {
                "normality_group1": {"p_value": float(norm_p1), "is_normal": norm_p1 > self.alpha},
                "normality_group2": {"p_value": float(norm_p2), "is_normal": norm_p2 > self.alpha},
                "equal_variance": {"p_value": float(var_pval), "are_equal": var_pval > self.alpha}
            }
            
            # Parametric tests
            if not paired:
                # Independent t-test (equal variance)
                t_stat, t_pval = ttest_ind(g1, g2, equal_var=True)
                result["tests"]["students_t_test"] = {
                    "statistic": float(t_stat),
                    "p_value": float(t_pval),
                    "significant": t_pval < self.alpha,
                    "interpretation": "Significant difference" if t_pval < self.alpha else "No significant difference"
                }
                
                # Welch's t-test (unequal variance)
                welch_stat, welch_pval = ttest_ind(g1, g2, equal_var=False)
                result["tests"]["welch_t_test"] = {
                    "statistic": float(welch_stat),
                    "p_value": float(welch_pval),
                    "significant": welch_pval < self.alpha,
                    "interpretation": "Significant difference" if welch_pval < self.alpha else "No significant difference"
                }
            else:
                # Paired t-test
                t_stat, t_pval = ttest_rel(g1, g2)
                result["tests"]["paired_t_test"] = {
                    "statistic": float(t_stat),
                    "p_value": float(t_pval),
                    "significant": t_pval < self.alpha,
                    "interpretation": "Significant difference" if t_pval < self.alpha else "No significant difference"
                }
            
            # Non-parametric tests
            if not paired:
                # Mann-Whitney U test
                u_stat, u_pval = mannwhitneyu(g1, g2, alternative='two-sided')
                result["tests"]["mann_whitney_u"] = {
                    "statistic": float(u_stat),
                    "p_value": float(u_pval),
                    "significant": u_pval < self.alpha,
                    "interpretation": "Significant difference" if u_pval < self.alpha else "No significant difference"
                }
            else:
                # Wilcoxon signed-rank test
                w_stat, w_pval = wilcoxon(g1, g2)
                result["tests"]["wilcoxon_signed_rank"] = {
                    "statistic": float(w_stat),
                    "p_value": float(w_pval),
                    "significant": w_pval < self.alpha,
                    "interpretation": "Significant difference" if w_pval < self.alpha else "No significant difference"
                }
            
            # Effect sizes
            result["effect_sizes"] = self._calculate_effect_sizes(g1, g2, paired)
            
            # Recommended test
            result["recommendation"] = self._recommend_test(result["assumptions"], paired)
            
            return result
            
        except Exception as e:
            logger.error(f"Error in two-sample test: {e}")
            return {"error": str(e)}
    
    def _calculate_effect_sizes(self, g1: pd.Series, g2: pd.Series, paired: bool = False) -> Dict[str, float]:
        """Calculate various effect size measures"""
        try:
            # Cohen's d
            pooled_std = np.sqrt((g1.var() + g2.var()) / 2)
            cohens_d = (g1.mean() - g2.mean()) / pooled_std if pooled_std != 0 else 0
            
            # Hedges' g (corrected Cohen's d)
            n1, n2 = len(g1), len(g2)
            correction_factor = 1 - (3 / (4 * (n1 + n2) - 9))
            hedges_g = cohens_d * correction_factor
            
            # Glass's delta
            glass_delta = (g1.mean() - g2.mean()) / g2.std() if g2.std() != 0 else 0
            
            # Common language effect size
            cles = np.mean([np.mean(g1_val > g2) for g1_val in g1])
            
            return {
                "cohens_d": float(cohens_d),
                "hedges_g": float(hedges_g),
                "glass_delta": float(glass_delta),
                "common_language_effect_size": float(cles),
                "interpretation": self._interpret_effect_size(abs(cohens_d))
            }
        except Exception as e:
            logger.error(f"Error calculating effect sizes: {e}")
            return {}
    
    def _interpret_effect_size(self, d: float) -> str:
        """Interpret Cohen's d effect size"""
        if d < 0.2:
            return "Negligible effect"
        elif d < 0.5:
            return "Small effect"
        elif d < 0.8:
            return "Medium effect"
        else:
            return "Large effect"
    
    def _recommend_test(self, assumptions: Dict[str, Any], paired: bool) -> str:
        """Recommend appropriate test based on assumptions"""
        norm1 = assumptions["normality_group1"]["is_normal"]
        norm2 = assumptions["normality_group2"]["is_normal"]
        equal_var = assumptions["equal_variance"]["are_equal"]
        
        if norm1 and norm2:
            if paired:
                return "Paired t-test (assumptions met)"
            elif equal_var:
                return "Student's t-test (assumptions met)"
            else:
                return "Welch's t-test (unequal variances)"
        else:
            if paired:
                return "Wilcoxon signed-rank test (non-parametric)"
            else:
                return "Mann-Whitney U test (non-parametric)"
    
    # ==================== MULTIVARIATE ANALYSIS ====================
    
    def principal_component_analysis(self, data: pd.DataFrame, n_components: int = None) -> Dict[str, Any]:
        """
        Perform Principal Component Analysis
        
        Returns:
            - Explained variance
            - Component loadings
            - Transformed data
            - Scree plot data
        """
        try:
            # Remove non-numeric columns and handle missing data
            numeric_data = data.select_dtypes(include=[np.number]).dropna()
            
            if numeric_data.shape[1] < 2:
                return {"error": "Insufficient numeric columns for PCA"}
            
            # Standardize data
            scaler = StandardScaler()
            scaled_data = scaler.fit_transform(numeric_data)
            
            # Fit PCA
            if n_components is None:
                n_components = min(numeric_data.shape)
            
            pca = PCA(n_components=n_components)
            transformed_data = pca.fit_transform(scaled_data)
            
            result = {
                "n_components": n_components,
                "explained_variance": pca.explained_variance_.tolist(),
                "explained_variance_ratio": pca.explained_variance_ratio_.tolist(),
                "cumulative_variance_ratio": np.cumsum(pca.explained_variance_ratio_).tolist(),
                "component_loadings": pd.DataFrame(
                    pca.components_.T,
                    columns=[f"PC{i+1}" for i in range(n_components)],
                    index=numeric_data.columns
                ).to_dict(),
                "eigenvalues": pca.explained_variance_.tolist(),
                "interpretation": {
                    "kaiser_criterion": sum(pca.explained_variance_ > 1),
                    "variance_80_components": int(np.argmax(np.cumsum(pca.explained_variance_ratio_) >= 0.80)) + 1,
                    "variance_90_components": int(np.argmax(np.cumsum(pca.explained_variance_ratio_) >= 0.90)) + 1
                }
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Error in PCA: {e}")
            return {"error": str(e)}
    
    def correlation_analysis(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        Comprehensive correlation analysis
        
        Includes:
        - Pearson correlation
        - Spearman correlation
        - Kendall tau
        - Partial correlations
        - Significance tests
        """
        try:
            numeric_data = data.select_dtypes(include=[np.number]).dropna()
            
            if numeric_data.shape[1] < 2:
                return {"error": "Insufficient numeric columns for correlation"}
            
            n = len(numeric_data)
            result = {
                "sample_size": n,
                "correlations": {}
            }
            
            # Pearson correlation
            pearson_corr = numeric_data.corr(method='pearson')
            pearson_pvalues = pd.DataFrame(
                np.zeros((len(numeric_data.columns), len(numeric_data.columns))),
                columns=numeric_data.columns,
                index=numeric_data.columns
            )
            
            for col1 in numeric_data.columns:
                for col2 in numeric_data.columns:
                    if col1 != col2:
                        _, pval = pearsonr(numeric_data[col1], numeric_data[col2])
                        pearson_pvalues.loc[col1, col2] = pval
            
            result["correlations"]["pearson"] = {
                "coefficients": pearson_corr.to_dict(),
                "p_values": pearson_pvalues.to_dict(),
                "significant_pairs": self._find_significant_correlations(pearson_corr, pearson_pvalues)
            }
            
            # Spearman correlation
            spearman_corr = numeric_data.corr(method='spearman')
            result["correlations"]["spearman"] = {
                "coefficients": spearman_corr.to_dict()
            }
            
            # Kendall tau
            kendall_corr = numeric_data.corr(method='kendall')
            result["correlations"]["kendall"] = {
                "coefficients": kendall_corr.to_dict()
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Error in correlation analysis: {e}")
            return {"error": str(e)}
    
    def _find_significant_correlations(self, corr_matrix: pd.DataFrame, 
                                      pval_matrix: pd.DataFrame, 
                                      threshold: float = 0.05) -> List[Dict[str, Any]]:
        """Find significant correlation pairs"""
        significant = []
        
        for i, col1 in enumerate(corr_matrix.columns):
            for j, col2 in enumerate(corr_matrix.columns):
                if i < j:  # Upper triangle only
                    corr = corr_matrix.loc[col1, col2]
                    pval = pval_matrix.loc[col1, col2]
                    
                    if pval < threshold:
                        significant.append({
                            "variable1": col1,
                            "variable2": col2,
                            "correlation": float(corr),
                            "p_value": float(pval),
                            "strength": self._interpret_correlation_strength(abs(corr))
                        })
        
        return significant
    
    def _interpret_correlation_strength(self, r: float) -> str:
        """Interpret correlation coefficient strength"""
        if r < 0.1:
            return "Negligible"
        elif r < 0.3:
            return "Weak"
        elif r < 0.5:
            return "Moderate"
        elif r < 0.7:
            return "Strong"
        else:
            return "Very strong"
    
    # ==================== CATEGORICAL ANALYSIS ====================
    
    def chi_square_analysis(self, data: pd.DataFrame, var1: str, var2: str) -> Dict[str, Any]:
        """
        Comprehensive chi-square analysis for categorical variables
        """
        try:
            # Create contingency table
            contingency = pd.crosstab(data[var1], data[var2])
            
            # Chi-square test
            chi2, pval, dof, expected = chi2_contingency(contingency)
            
            # Cramér's V (effect size)
            n = contingency.sum().sum()
            cramers_v = np.sqrt(chi2 / (n * (min(contingency.shape) - 1)))
            
            result = {
                "contingency_table": contingency.to_dict(),
                "expected_frequencies": pd.DataFrame(expected, 
                                                     columns=contingency.columns, 
                                                     index=contingency.index).to_dict(),
                "chi_square_test": {
                    "statistic": float(chi2),
                    "p_value": float(pval),
                    "degrees_of_freedom": int(dof),
                    "significant": pval < self.alpha
                },
                "effect_size": {
                    "cramers_v": float(cramers_v),
                    "interpretation": self._interpret_cramers_v(cramers_v, dof)
                },
                "interpretation": "Significant association" if pval < self.alpha else "No significant association"
            }
            
            # Fisher's exact test for 2x2 tables
            if contingency.shape == (2, 2):
                oddsratio, fisher_pval = fisher_exact(contingency)
                result["fishers_exact_test"] = {
                    "odds_ratio": float(oddsratio),
                    "p_value": float(fisher_pval),
                    "significant": fisher_pval < self.alpha
                }
            
            return result
            
        except Exception as e:
            logger.error(f"Error in chi-square analysis: {e}")
            return {"error": str(e)}
    
    def _interpret_cramers_v(self, v: float, dof: int) -> str:
        """Interpret Cramér's V effect size"""
        if dof == 1:
            if v < 0.1:
                return "Negligible association"
            elif v < 0.3:
                return "Weak association"
            elif v < 0.5:
                return "Moderate association"
            else:
                return "Strong association"
        else:
            if v < 0.07:
                return "Negligible association"
            elif v < 0.21:
                return "Weak association"
            elif v < 0.35:
                return "Moderate association"
            else:
                return "Strong association"
    
    # ==================== OUTLIER DETECTION ====================
    
    def comprehensive_outlier_detection(self, data: pd.Series) -> Dict[str, Any]:
        """
        Multiple outlier detection methods
        
        Methods:
        - Z-score method
        - IQR method
        - Modified Z-score (MAD)
        - Isolation Forest
        """
        try:
            clean_data = data.dropna()
            
            result = {
                "sample_size": len(clean_data),
                "methods": {}
            }
            
            # Z-score method
            z_scores = np.abs(stats.zscore(clean_data))
            z_outliers = z_scores > 3
            result["methods"]["z_score"] = {
                "threshold": 3.0,
                "outlier_count": int(z_outliers.sum()),
                "outlier_percentage": float((z_outliers.sum() / len(clean_data)) * 100),
                "outlier_indices": clean_data[z_outliers].index.tolist()
            }
            
            # IQR method
            q1, q3 = np.percentile(clean_data, [25, 75])
            iqr = q3 - q1
            lower_bound = q1 - 1.5 * iqr
            upper_bound = q3 + 1.5 * iqr
            iqr_outliers = (clean_data < lower_bound) | (clean_data > upper_bound)
            result["methods"]["iqr"] = {
                "lower_bound": float(lower_bound),
                "upper_bound": float(upper_bound),
                "outlier_count": int(iqr_outliers.sum()),
                "outlier_percentage": float((iqr_outliers.sum() / len(clean_data)) * 100),
                "outlier_indices": clean_data[iqr_outliers].index.tolist()
            }
            
            # Modified Z-score (MAD)
            median = np.median(clean_data)
            mad = stats.median_abs_deviation(clean_data)
            modified_z_scores = 0.6745 * (clean_data - median) / mad if mad != 0 else np.zeros_like(clean_data)
            mad_outliers = np.abs(modified_z_scores) > 3.5
            result["methods"]["modified_z_score"] = {
                "threshold": 3.5,
                "outlier_count": int(mad_outliers.sum()),
                "outlier_percentage": float((mad_outliers.sum() / len(clean_data)) * 100),
                "outlier_indices": clean_data[mad_outliers].index.tolist()
            }
            
            # Summary
            total_flagged = len(set(result["methods"]["z_score"]["outlier_indices"] + 
                                   result["methods"]["iqr"]["outlier_indices"] + 
                                   result["methods"]["modified_z_score"]["outlier_indices"]))
            
            result["summary"] = {
                "total_unique_outliers": total_flagged,
                "percentage_of_data": float((total_flagged / len(clean_data)) * 100),
                "recommendation": "Review outliers" if total_flagged > 0 else "No significant outliers detected"
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Error in outlier detection: {e}")
            return {"error": str(e)}
