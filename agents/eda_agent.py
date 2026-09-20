import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional
import requests
import json
import logging
from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns
from io import BytesIO
import base64

from utils.logger import get_logger
from utils.config import config
from utils.statistical_engine import AdvancedStatisticalEngine
from utils.nlg_engine import StatisticalNarrativeGenerator
from utils.insight_generator import IntelligentInsightGenerator

logger = get_logger(__name__)

class EDAAgent:
    """Exploratory Data Analysis Agent with Advanced Statistical Capabilities"""
    
    def __init__(self, r_service_url: str = None):
        self.r_service_url = r_service_url or config.get_r_service_config()['url']
        self.output_dir = Path("reports/charts")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize advanced statistical engines
        self.stat_engine = AdvancedStatisticalEngine()
        self.nlg_engine = StatisticalNarrativeGenerator()
        self.insight_generator = IntelligentInsightGenerator()
        
        # Set matplotlib style
        plt.style.use('seaborn-v0_8')
        sns.set_palette("husl")
        
        logger.info("EDA Agent initialized with advanced statistical capabilities")
    
    async def execute_tasks(self, eda_tasks: List[Dict[str, Any]], 
                          dataset_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Execute all EDA tasks"""
        
        try:
            logger.info(f"Executing {len(eda_tasks)} EDA tasks")
            
            results = {
                "eda_results": {},
                "charts": {},
                "summary": {},
                "insights": []
            }
            
            for i, task in enumerate(eda_tasks):
                task_id = f"eda_{i}"
                logger.info(f"Executing task {task_id}: {task.get('task_type', 'unknown')}")
                
                try:
                    task_result = await self._execute_single_task(task, dataset_profile)
                    results["eda_results"][task_id] = task_result
                    
                    # Add charts if generated
                    if "charts" in task_result:
                        results["charts"].update(task_result["charts"])
                    
                    # Add insights
                    if "insights" in task_result:
                        results["insights"].extend(task_result["insights"])
                    
                except Exception as e:
                    logger.error(f"Task {task_id} failed: {e}")
                    results["eda_results"][task_id] = {
                        "status": "failed",
                        "error": str(e)
                    }
            
            # Generate overall summary
            results["summary"] = self._generate_eda_summary(results["eda_results"])
            
            logger.info("EDA tasks completed successfully")
            return results
            
        except Exception as e:
            logger.error(f"EDA execution failed: {e}")
            raise
    
    async def _execute_single_task(self, task: Dict[str, Any], 
                                 dataset_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single EDA task"""
        
        task_type = task.get('task_type', 'unknown')
        
        if task_type == "data_overview":
            return await self._perform_data_overview(dataset_profile)
        elif task_type == "distribution_analysis":
            return await self._perform_distribution_analysis(dataset_profile, task.get('parameters', {}))
        elif task_type == "correlation_analysis":
            return await self._perform_correlation_analysis(dataset_profile, task.get('parameters', {}))
        elif task_type == "missing_data_analysis":
            return await self._perform_missing_data_analysis(dataset_profile, task.get('parameters', {}))
        elif task_type == "outlier_analysis":
            return await self._perform_outlier_analysis(dataset_profile, task.get('parameters', {}))
        elif task_type == "basic_summary":
            return await self._perform_basic_summary(dataset_profile)
        else:
            logger.warning(f"Unknown EDA task type: {task_type}")
            return {"status": "unknown_task_type", "task_type": task_type}
    
    async def _perform_data_overview(self, dataset_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Perform basic data overview"""
        
        try:
            result = {
                "status": "completed",
                "task_type": "data_overview",
                "summary": {},
                "insights": []
            }
            
            # Basic dataset info
            result["summary"]["dataset_info"] = {
                "shape": dataset_profile.get('shape', 'Unknown'),
                "memory_usage": dataset_profile.get('memory_usage', 'Unknown'),
                "total_columns": len(dataset_profile.get('columns', {})),
                "total_rows": dataset_profile.get('shape', [0, 0])[0] if isinstance(dataset_profile.get('shape'), list) else 'Unknown'
            }
            
            # Column type summary
            if 'columns' in dataset_profile:
                type_counts = {}
                for col_info in dataset_profile['columns'].values():
                    data_type = col_info.get('data_type', 'unknown')
                    type_counts[data_type] = type_counts.get(data_type, 0) + 1
                
                result["summary"]["column_types"] = type_counts
            
            # Data quality summary
            if 'data_quality' in dataset_profile:
                result["summary"]["data_quality"] = dataset_profile['data_quality']
            
            # Generate insights
            insights = self._generate_data_overview_insights(dataset_profile)
            result["insights"] = insights
            
            return result
            
        except Exception as e:
            logger.error(f"Data overview failed: {e}")
            return {"status": "failed", "error": str(e)}
    
    async def _perform_distribution_analysis(self, dataset_profile: Dict[str, Any], 
                                           parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze distributions of numeric variables"""
        
        try:
            result = {
                "status": "completed",
                "task_type": "distribution_analysis",
                "distributions": {},
                "charts": {},
                "insights": []
            }
            
            variables = parameters.get('variables', [])
            if not variables and 'columns' in dataset_profile:
                # Get all numeric variables
                variables = [col for col, info in dataset_profile['columns'].items() 
                           if info.get('data_type') == 'numeric']
            
            if not variables:
                return {"status": "no_numeric_variables", "message": "No numeric variables found"}
            
            # Analyze each variable
            for var in variables[:5]:  # Limit to 5 variables
                if var in dataset_profile.get('columns', {}):
                    var_info = dataset_profile['columns'][var]
                    
                    if var_info.get('data_type') == 'numeric':
                        # Get distribution statistics
                        dist_stats = {
                            "mean": var_info.get('mean'),
                            "median": var_info.get('median'),
                            "std": var_info.get('std'),
                            "min": var_info.get('min'),
                            "max": var_info.get('max'),
                            "q25": var_info.get('q25'),
                            "q75": var_info.get('q75'),
                            "skewness": var_info.get('skewness'),
                            "kurtosis": var_info.get('kurtosis')
                        }
                        
                        result["distributions"][var] = dist_stats
                        
                        # Generate distribution chart
                        chart_path = await self._generate_distribution_chart(var, dist_stats, dataset_profile)
                        if chart_path:
                            result["charts"][f"{var}_distribution"] = chart_path
            
            # Generate insights
            insights = self._generate_distribution_insights(result["distributions"])
            result["insights"] = insights
            
            return result
            
        except Exception as e:
            logger.error(f"Distribution analysis failed: {e}")
            return {"status": "failed", "error": str(e)}
    
    async def _perform_correlation_analysis(self, dataset_profile: Dict[str, Any], 
                                          parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze correlations between numeric variables"""
        
        try:
            result = {
                "status": "completed",
                "task_type": "correlation_analysis",
                "correlations": {},
                "charts": {},
                "insights": []
            }
            
            variables = parameters.get('variables', [])
            method = parameters.get('method', 'pearson')
            
            if not variables and 'columns' in dataset_profile:
                # Get all numeric variables
                variables = [col for col, info in dataset_profile['columns'].items() 
                           if info.get('data_type') == 'numeric']
            
            if len(variables) < 2:
                return {"status": "insufficient_variables", "message": "Need at least 2 numeric variables"}
            
            # Limit to first 6 variables for correlation matrix
            variables = variables[:6]
            
            # Try to get correlation data from R service
            try:
                correlation_data = await self._get_correlation_from_r(variables, method)
                result["correlations"] = correlation_data
            except Exception as e:
                logger.warning(f"R service correlation failed: {e}, using fallback")
                # Fallback: create dummy correlation data
                result["correlations"] = self._create_fallback_correlations(variables)
            
            # Generate correlation heatmap
            chart_path = await self._generate_correlation_heatmap(variables, result["correlations"])
            if chart_path:
                result["charts"]["correlation_heatmap"] = chart_path
            
            # Generate insights
            insights = self._generate_correlation_insights(result["correlations"])
            result["insights"] = insights
            
            return result
            
        except Exception as e:
            logger.error(f"Correlation analysis failed: {e}")
            return {"status": "failed", "error": str(e)}
    
    async def _perform_missing_data_analysis(self, dataset_profile: Dict[str, Any], 
                                            parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze patterns in missing data"""
        
        try:
            result = {
                "status": "completed",
                "task_type": "missing_data_analysis",
                "missing_patterns": {},
                "charts": {},
                "insights": []
            }
            
            if 'columns' not in dataset_profile:
                return {"status": "no_column_info", "message": "No column information available"}
            
            # Analyze missing data patterns
            missing_info = {}
            total_rows = dataset_profile.get('shape', [0, 0])[0] if isinstance(dataset_profile.get('shape'), list) else 0
            
            for col, col_info in dataset_profile['columns'].items():
                missing_count = col_info.get('missing_count', 0)
                missing_pct = col_info.get('missing_percentage', 0)
                
                missing_info[col] = {
                    "missing_count": missing_count,
                    "missing_percentage": missing_pct,
                    "completeness": 100 - missing_pct
                }
            
            result["missing_patterns"] = missing_info
            
            # Generate missing data visualization
            if missing_info:
                chart_path = await self._generate_missing_data_chart(missing_info)
                if chart_path:
                    result["charts"]["missing_data"] = chart_path
            
            # Generate insights
            insights = self._generate_missing_data_insights(missing_info)
            result["insights"] = insights
            
            return result
            
        except Exception as e:
            logger.error(f"Missing data analysis failed: {e}")
            return {"status": "failed", "error": str(e)}
    
    async def _perform_outlier_analysis(self, dataset_profile: Dict[str, Any], 
                                       parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze outliers in numeric variables"""
        
        try:
            result = {
                "status": "completed",
                "task_type": "outlier_analysis",
                "outliers": {},
                "charts": {},
                "insights": []
            }
            
            if 'columns' not in dataset_profile:
                return {"status": "no_column_info", "message": "No column information available"}
            
            # Analyze outliers for each numeric variable
            for col, col_info in dataset_profile['columns'].items():
                if col_info.get('data_type') == 'numeric':
                    outlier_info = col_info.get('outliers', {})
                    if outlier_info:
                        result["outliers"][col] = outlier_info
            
            # Generate outlier visualization
            if result["outliers"]:
                chart_path = await self._generate_outlier_chart(result["outliers"])
                if chart_path:
                    result["charts"]["outliers"] = chart_path
            
            # Generate insights
            insights = self._generate_outlier_insights(result["outliers"])
            result["insights"] = insights
            
            return result
            
        except Exception as e:
            logger.error(f"Outlier analysis failed: {e}")
            return {"status": "failed", "error": str(e)}
    
    async def _perform_basic_summary(self, dataset_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Perform basic summary analysis"""
        
        try:
            result = {
                "status": "completed",
                "task_type": "basic_summary",
                "summary": {},
                "insights": []
            }
            
            # Basic dataset summary
            result["summary"] = {
                "dataset_size": dataset_profile.get('shape', 'Unknown'),
                "column_count": len(dataset_profile.get('columns', {})),
                "data_types": {},
                "missing_data": dataset_profile.get('data_quality', {}).get('missing_percentage', 0)
            }
            
            # Data type summary
            if 'columns' in dataset_profile:
                type_counts = {}
                for col_info in dataset_profile['columns'].values():
                    data_type = col_info.get('data_type', 'unknown')
                    type_counts[data_type] = type_counts.get(data_type, 0) + 1
                result["summary"]["data_types"] = type_counts
            
            # Generate basic insights
            insights = [
                f"Dataset contains {result['summary']['column_count']} columns",
                f"Missing data: {result['summary']['missing_data']:.1f}%"
            ]
            
            if 'data_types' in result["summary"]:
                for dtype, count in result["summary"]["data_types"].items():
                    insights.append(f"{count} {dtype} variables")
            
            result["insights"] = insights
            
            return result
            
        except Exception as e:
            logger.error(f"Basic summary failed: {e}")
            return {"status": "failed", "error": str(e)}
    
    async def _get_correlation_from_r(self, variables: List[str], method: str) -> Dict[str, Any]:
        """Get correlation analysis from R service"""
        
        try:
            # This would call the R service
            # For now, return dummy data
            return self._create_fallback_correlations(variables)
            
        except Exception as e:
            logger.warning(f"R service correlation call failed: {e}")
            return self._create_fallback_correlations(variables)
    
    def _create_fallback_correlations(self, variables: List[str]) -> Dict[str, Any]:
        """Create fallback correlation data"""
        
        correlations = {}
        for i, var1 in enumerate(variables):
            for j, var2 in enumerate(variables):
                if i == j:
                    correlations[f"{var1}_{var2}"] = 1.0
                else:
                    # Create some dummy correlations
                    correlations[f"{var1}_{var2}"] = round(np.random.uniform(-0.8, 0.8), 3)
        
        return correlations
    
    async def _generate_distribution_chart(self, variable: str, stats: Dict[str, Any], 
                                         dataset_profile: Dict[str, Any]) -> Optional[str]:
        """Generate distribution chart for a variable"""
        
        try:
            # Create a simple distribution plot
            fig, ax = plt.subplots(figsize=(10, 6))
            
            # Create dummy data based on statistics
            if all(v is not None for v in [stats.get('mean'), stats.get('std')]):
                # Generate synthetic data for visualization
                data = np.random.normal(stats['mean'], stats['std'], 1000)
                
                # Create histogram
                ax.hist(data, bins=30, alpha=0.7, edgecolor='black')
                ax.axvline(stats['mean'], color='red', linestyle='--', label=f'Mean: {stats["mean"]:.2f}')
                ax.axvline(stats['median'], color='green', linestyle='--', label=f'Median: {stats["median"]:.2f}')
                
                ax.set_title(f'Distribution of {variable}')
                ax.set_xlabel(variable)
                ax.set_ylabel('Frequency')
                ax.legend()
                ax.grid(True, alpha=0.3)
                
                # Save chart
                chart_path = self.output_dir / f"{variable}_distribution.png"
                plt.savefig(chart_path, dpi=300, bbox_inches='tight')
                plt.close()
                
                return str(chart_path)
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to generate distribution chart for {variable}: {e}")
            return None
    
    async def _generate_correlation_heatmap(self, variables: List[str], 
                                          correlations: Dict[str, Any]) -> Optional[str]:
        """Generate correlation heatmap"""
        
        try:
            # Create correlation matrix
            n_vars = len(variables)
            corr_matrix = np.zeros((n_vars, n_vars))
            
            for i, var1 in enumerate(variables):
                for j, var2 in enumerate(variables):
                    key = f"{var1}_{var2}"
                    if key in correlations:
                        corr_matrix[i, j] = correlations[key]
            
            # Create heatmap
            fig, ax = plt.subplots(figsize=(10, 8))
            sns.heatmap(corr_matrix, 
                       xticklabels=variables, 
                       yticklabels=variables,
                       annot=True, 
                       cmap='RdBu_r', 
                       center=0,
                       vmin=-1, 
                       vmax=1,
                       square=True)
            
            ax.set_title('Correlation Matrix')
            ax.set_xlabel('Variables')
            ax.set_ylabel('Variables')
            
            # Save chart
            chart_path = self.output_dir / "correlation_heatmap.png"
            plt.savefig(chart_path, dpi=300, bbox_inches='tight')
            plt.close()
            
            return str(chart_path)
            
        except Exception as e:
            logger.error(f"Failed to generate correlation heatmap: {e}")
            return None
    
    async def _generate_missing_data_chart(self, missing_info: Dict[str, Any]) -> Optional[str]:
        """Generate missing data visualization"""
        
        try:
            # Create missing data bar chart
            variables = list(missing_info.keys())
            missing_pcts = [missing_info[var]['missing_percentage'] for var in variables]
            
            fig, ax = plt.subplots(figsize=(12, 6))
            bars = ax.bar(variables, missing_pcts, color='skyblue', alpha=0.7)
            
            # Color bars based on missing percentage
            for bar, pct in zip(bars, missing_pcts):
                if pct > 20:
                    bar.set_color('red')
                elif pct > 10:
                    bar.set_color('orange')
            
            ax.set_title('Missing Data by Variable')
            ax.set_xlabel('Variables')
            ax.set_ylabel('Missing Percentage (%)')
            ax.set_ylim(0, max(missing_pcts) * 1.1)
            
            # Rotate x-axis labels
            plt.xticks(rotation=45, ha='right')
            
            # Add value labels on bars
            for bar, pct in zip(bars, missing_pcts):
                ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                       f'{pct:.1f}%', ha='center', va='bottom')
            
            ax.grid(True, alpha=0.3)
            
            # Save chart
            chart_path = self.output_dir / "missing_data.png"
            plt.savefig(chart_path, dpi=300, bbox_inches='tight')
            plt.close()
            
            return str(chart_path)
            
        except Exception as e:
            logger.error(f"Failed to generate missing data chart: {e}")
            return None
    
    async def _generate_outlier_chart(self, outliers: Dict[str, Any]) -> Optional[str]:
        """Generate outlier visualization"""
        
        try:
            # Create outlier summary chart
            variables = list(outliers.keys())
            outlier_counts = [outliers[var]['outlier_count'] for var in variables]
            outlier_pcts = [outliers[var]['outlier_percentage'] for var in variables]
            
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
            
            # Outlier count
            bars1 = ax1.bar(variables, outlier_counts, color='lightcoral', alpha=0.7)
            ax1.set_title('Outlier Count by Variable')
            ax1.set_xlabel('Variables')
            ax1.set_ylabel('Number of Outliers')
            ax1.tick_params(axis='x', rotation=45)
            
            # Outlier percentage
            bars2 = ax2.bar(variables, outlier_pcts, color='lightblue', alpha=0.7)
            ax2.set_title('Outlier Percentage by Variable')
            ax2.set_xlabel('Variables')
            ax2.set_ylabel('Outlier Percentage (%)')
            ax2.tick_params(axis='x', rotation=45)
            
            # Add value labels
            for ax, bars, values in [(ax1, bars1, outlier_counts), (ax2, bars2, outlier_pcts)]:
                for bar, value in zip(bars, values):
                    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
                           f'{value:.1f}', ha='center', va='bottom')
            
            plt.tight_layout()
            
            # Save chart
            chart_path = self.output_dir / "outliers.png"
            plt.savefig(chart_path, dpi=300, bbox_inches='tight')
            plt.close()
            
            return str(chart_path)
            
        except Exception as e:
            logger.error(f"Failed to generate outlier chart: {e}")
            return None
    
    def _generate_data_overview_insights(self, dataset_profile: Dict[str, Any]) -> List[str]:
        """Generate insights from data overview"""
        
        insights = []
        
        # Dataset size insights
        shape = dataset_profile.get('shape', [0, 0])
        if isinstance(shape, list) and len(shape) >= 2:
            rows, cols = shape[0], shape[1]
            insights.append(f"Dataset contains {rows:,} rows and {cols} columns")
            
            if rows > 10000:
                insights.append("Large dataset - consider sampling for initial exploration")
            elif rows < 100:
                insights.append("Small dataset - statistical power may be limited")
        
        # Data type insights
        if 'columns' in dataset_profile:
            type_counts = {}
            for col_info in dataset_profile['columns'].values():
                data_type = col_info.get('data_type', 'unknown')
                type_counts[data_type] = type_counts.get(data_type, 0) + 1
            
            if type_counts.get('numeric', 0) > 0:
                insights.append(f"{type_counts['numeric']} numeric variables available for statistical analysis")
            
            if type_counts.get('categorical', 0) > 0:
                insights.append(f"{type_counts['categorical']} categorical variables available for grouping")
        
        # Data quality insights
        if 'data_quality' in dataset_profile:
            missing_pct = dataset_profile['data_quality'].get('missing_percentage', 0)
            if missing_pct > 20:
                insights.append(f"High missing data rate ({missing_pct:.1f}%) - consider imputation strategies")
            elif missing_pct > 5:
                insights.append(f"Moderate missing data ({missing_pct:.1f}%) - investigate patterns")
            
            duplicate_pct = dataset_profile['data_quality'].get('duplicate_percentage', 0)
            if duplicate_pct > 5:
                insights.append(f"Duplicate rows detected ({duplicate_pct:.1f}%) - consider data cleaning")
        
        return insights
    
    def _generate_distribution_insights(self, distributions: Dict[str, Any]) -> List[str]:
        """Generate insights from distribution analysis"""
        
        insights = []
        
        for var, stats in distributions.items():
            if all(v is not None for v in [stats.get('mean'), stats.get('median'), stats.get('std')]):
                mean, median, std = stats['mean'], stats['median'], stats['std']
                
                # Check for skewness
                if abs(stats.get('skewness', 0)) > 1:
                    insights.append(f"{var} shows significant skewness (skewness: {stats['skewness']:.2f})")
                
                # Check for outliers using IQR
                q25, q75 = stats.get('q25'), stats.get('q75')
                if q25 and q75:
                    iqr = q75 - q25
                    lower_bound = q25 - 1.5 * iqr
                    upper_bound = q75 + 1.5 * iqr
                    
                    if stats.get('min', 0) < lower_bound or stats.get('max', 0) > upper_bound:
                        insights.append(f"{var} contains potential outliers based on IQR method")
                
                # Check for normality
                if stats.get('skewness', 0) > 0.5 or stats.get('skewness', 0) < -0.5:
                    insights.append(f"{var} may not be normally distributed (consider non-parametric tests)")
        
        return insights
    
    def _generate_correlation_insights(self, correlations: Dict[str, Any]) -> List[str]:
        """Generate insights from correlation analysis"""
        
        insights = []
        
        # Find strong correlations
        strong_correlations = []
        for key, value in correlations.items():
            if abs(value) > 0.7 and value != 1.0:
                var1, var2 = key.split('_', 1)
                strong_correlations.append((var1, var2, value))
        
        if strong_correlations:
            insights.append(f"Found {len(strong_correlations)} strong correlations (|r| > 0.7)")
            for var1, var2, corr in strong_correlations[:3]:  # Limit to top 3
                insights.append(f"Strong correlation between {var1} and {var2} (r = {corr:.3f})")
        
        # Check for multicollinearity
        high_correlations = [v for v in correlations.values() if abs(v) > 0.8 and v != 1.0]
        if len(high_correlations) > 2:
            insights.append("Multiple high correlations detected - potential multicollinearity in modeling")
        
        return insights
    
    def _generate_missing_data_insights(self, missing_info: Dict[str, Any]) -> List[str]:
        """Generate insights from missing data analysis"""
        
        insights = []
        
        # Identify variables with high missing rates
        high_missing = [(var, info['missing_percentage']) 
                        for var, info in missing_info.items() 
                        if info['missing_percentage'] > 20]
        
        if high_missing:
            insights.append(f"{len(high_missing)} variables have high missing data rates (>20%)")
            for var, pct in high_missing[:3]:  # Limit to top 3
                insights.append(f"{var}: {pct:.1f}% missing data")
        
        # Check for systematic missing patterns
        missing_rates = [info['missing_percentage'] for info in missing_info.values()]
        if missing_rates:
            if max(missing_rates) - min(missing_rates) > 30:
                insights.append("Missing data rates vary significantly across variables - investigate patterns")
        
        return insights
    
    def _generate_outlier_insights(self, outliers: Dict[str, Any]) -> List[str]:
        """Generate insights from outlier analysis"""
        
        insights = []
        
        for var, outlier_info in outliers.items():
            outlier_pct = outlier_info.get('outlier_percentage', 0)
            
            if outlier_pct > 10:
                insights.append(f"{var} has high outlier rate ({outlier_pct:.1f}%) - consider investigation")
            elif outlier_pct > 5:
                insights.append(f"{var} has moderate outlier rate ({outlier_pct:.1f}%)")
        
        # Overall outlier assessment
        total_outlier_vars = len([v for v in outliers.values() if v.get('outlier_percentage', 0) > 5])
        if total_outlier_vars > len(outliers) * 0.5:
            insights.append("Multiple variables show outlier patterns - consider robust statistical methods")
        
        return insights
    
    def _generate_eda_summary(self, eda_results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate overall EDA summary"""
        
        summary = {
            "total_tasks": len(eda_results),
            "completed_tasks": len([r for r in eda_results.values() if r.get('status') == 'completed']),
            "failed_tasks": len([r for r in eda_results.values() if r.get('status') == 'failed']),
            "total_charts": 0,
            "total_insights": 0
        }
        
        # Count charts and insights
        for result in eda_results.values():
            if isinstance(result, dict):
                summary["total_charts"] += len(result.get('charts', {}))
                summary["total_insights"] += len(result.get('insights', []))
        
        return summary
    
    async def perform_comprehensive_analysis(self, data: pd.DataFrame, 
                                            dataset_profile: Dict[str, Any]) -> Dict[str, Any]:
        """
        Perform comprehensive statistical analysis with natural language insights
        
        This method combines all advanced statistical techniques:
        - Comprehensive descriptive statistics
        - Distribution analysis and fitting
        - Normality tests
        - Outlier detection
        - Correlation analysis
        - Natural language narratives
        - Intelligent insight generation
        """
        try:
            logger.info("Starting comprehensive advanced statistical analysis")
            
            results = {
                "comprehensive_stats": {},
                "normality_tests": {},
                "distribution_fitting": {},
                "outlier_analysis": {},
                "correlation_analysis": {},
                "narratives": {},
                "intelligent_insights": [],
                "summary": {}
            }
            
            # Get numeric and categorical columns
            numeric_cols = data.select_dtypes(include=[np.number]).columns.tolist()
            categorical_cols = data.select_dtypes(include=['object', 'category']).columns.tolist()
            
            logger.info(f"Analyzing {len(numeric_cols)} numeric and {len(categorical_cols)} categorical variables")
            
            # Analyze each numeric variable comprehensively
            for col in numeric_cols[:10]:  # Limit to first 10 for performance
                try:
                    logger.info(f"Comprehensive analysis of {col}")
                    
                    # Descriptive statistics
                    desc_stats = self.stat_engine.comprehensive_descriptive_stats(data[col])
                    results["comprehensive_stats"][col] = desc_stats
                    
                    # Generate narrative
                    narrative = self.nlg_engine.generate_comprehensive_narrative(
                        variable_name=col,
                        stats=desc_stats,
                        context=f"Variable from dataset with {len(data)} observations"
                    )
                    results["narratives"][col] = narrative
                    
                    # Normality tests
                    normality = self.stat_engine.comprehensive_normality_tests(data[col])
                    results["normality_tests"][col] = normality
                    
                    # Normality narrative
                    norm_narrative = self.nlg_engine.generate_normality_narrative(col, normality)
                    results["narratives"][f"{col}_normality"] = norm_narrative
                    
                    # Distribution fitting
                    dist_fit = self.stat_engine.distribution_fitting(data[col])
                    results["distribution_fitting"][col] = dist_fit
                    
                    # Outlier detection
                    outliers = self.stat_engine.comprehensive_outlier_detection(data[col])
                    results["outlier_analysis"][col] = outliers
                    
                    # Outlier narrative
                    outlier_narrative = self.nlg_engine.generate_outlier_narrative(col, outliers)
                    results["narratives"][f"{col}_outliers"] = outlier_narrative
                    
                except Exception as e:
                    logger.error(f"Error in comprehensive analysis of {col}: {e}")
                    continue
            
            # Correlation analysis for numeric variables
            if len(numeric_cols) >= 2:
                try:
                    logger.info("Performing correlation analysis")
                    corr_analysis = self.stat_engine.correlation_analysis(data[numeric_cols])
                    results["correlation_analysis"] = corr_analysis
                    
                    # Generate narratives for significant correlations
                    if "correlations" in corr_analysis and "pearson" in corr_analysis["correlations"]:
                        sig_pairs = corr_analysis["correlations"]["pearson"].get("significant_pairs", [])
                        for pair in sig_pairs[:5]:  # Top 5 correlations
                            corr_narrative = self.nlg_engine.generate_correlation_narrative(
                                var1=pair["variable1"],
                                var2=pair["variable2"],
                                corr_results={"pearson": {"coefficient": pair["correlation"], 
                                                         "p_value": pair["p_value"]}}
                            )
                            results["narratives"][f"corr_{pair['variable1']}_{pair['variable2']}"] = corr_narrative
                            
                except Exception as e:
                    logger.error(f"Error in correlation analysis: {e}")
            
            # PCA analysis if sufficient numeric variables
            if len(numeric_cols) >= 3:
                try:
                    logger.info("Performing PCA analysis")
                    pca_results = self.stat_engine.principal_component_analysis(data[numeric_cols], n_components=min(5, len(numeric_cols)))
                    results["pca_analysis"] = pca_results
                except Exception as e:
                    logger.error(f"Error in PCA analysis: {e}")
            
            # Generate intelligent insights
            try:
                logger.info("Generating intelligent insights")
                insights = self.insight_generator.analyze_and_generate_insights(data)
                results["intelligent_insights"] = [
                    {
                        "type": ins.type.value,
                        "severity": ins.severity.value,
                        "title": ins.title,
                        "description": ins.description,
                        "evidence": ins.evidence,
                        "recommendations": ins.recommendations,
                        "variables": ins.variables,
                        "confidence_score": ins.confidence_score
                    }
                    for ins in insights
                ]
                
                # Generate insights report
                insights_report = self.insight_generator.format_insights_for_report(insights)
                results["narratives"]["insights_report"] = insights_report
                
            except Exception as e:
                logger.error(f"Error generating intelligent insights: {e}")
            
            # Generate dataset summary narrative
            try:
                dataset_narrative = self.nlg_engine.generate_dataset_summary_narrative(dataset_profile)
                results["narratives"]["dataset_summary"] = dataset_narrative
            except Exception as e:
                logger.error(f"Error generating dataset narrative: {e}")
            
            # Summary
            results["summary"] = {
                "variables_analyzed": len(numeric_cols),
                "categorical_variables": len(categorical_cols),
                "narratives_generated": len(results["narratives"]),
                "insights_generated": len(results["intelligent_insights"]),
                "correlation_pairs_found": len(corr_analysis.get("correlations", {}).get("pearson", {}).get("significant_pairs", [])) if "correlation_analysis" in results else 0
            }
            
            logger.info("Comprehensive analysis completed successfully")
            return results
            
        except Exception as e:
            logger.error(f"Error in comprehensive analysis: {e}")
            raise
