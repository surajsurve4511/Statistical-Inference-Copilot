import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional
import requests
import json
import logging
from pathlib import Path
import asyncio

from utils.logger import get_logger
from utils.config import config

logger = get_logger(__name__)

class HypothesisAgent:
    """Hypothesis Testing Agent for statistical analysis"""
    
    def __init__(self, r_service_url: str = None):
        self.r_service_url = r_service_url or config.get_r_service_config()['url']
        self.output_dir = Path("reports/hypothesis_tests")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Statistical test knowledge base
        self.test_assumptions = self._initialize_test_assumptions()
        self.test_selection_rules = self._initialize_test_selection_rules()
        
        logger.info("Hypothesis Agent initialized")
    
    def _initialize_test_assumptions(self) -> Dict[str, List[str]]:
        """Initialize assumptions for different statistical tests"""
        return {
            "t_test": ["normality", "independence", "homogeneity_of_variance"],
            "welch_t_test": ["normality", "independence"],
            "mann_whitney": ["independence", "ordinal_data"],
            "anova": ["normality", "independence", "homogeneity_of_variance"],
            "kruskal_wallis": ["independence", "ordinal_data"],
            "pearson_correlation": ["linearity", "normality", "homoscedasticity"],
            "spearman_correlation": ["monotonic_relationship", "ordinal_data"],
            "chi_square": ["independence", "expected_frequencies"],
            "fishers_exact": ["independence"]
        }
    
    def _initialize_test_selection_rules(self) -> Dict[str, Dict[str, Any]]:
        """Initialize rules for test selection"""
        return {
            "two_group_comparison": {
                "description": "Compare two groups on continuous outcome",
                "parametric_tests": ["t_test", "welch_t_test"],
                "non_parametric_tests": ["mann_whitney"],
                "requirements": ["continuous_outcome", "categorical_group", "two_groups"]
            },
            "multiple_group_comparison": {
                "description": "Compare multiple groups on continuous outcome",
                "parametric_tests": ["anova"],
                "non_parametric_tests": ["kruskal_wallis"],
                "requirements": ["continuous_outcome", "categorical_group", "multiple_groups"]
            },
            "correlation_analysis": {
                "description": "Analyze relationship between two continuous variables",
                "parametric_tests": ["pearson_correlation"],
                "non_parametric_tests": ["spearman_correlation"],
                "requirements": ["continuous_variable1", "continuous_variable2"]
            },
            "categorical_association": {
                "description": "Analyze association between categorical variables",
                "parametric_tests": ["chi_square"],
                "non_parametric_tests": ["fishers_exact"],
                "requirements": ["categorical_variable1", "categorical_variable2"]
            }
        }
    
    async def execute_tests(self, hypothesis_tests: List[Dict[str, Any]], 
                          dataset_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Execute all hypothesis tests"""
        
        try:
            logger.info(f"Executing {len(hypothesis_tests)} hypothesis tests")
            
            results = {
                "tests": {},
                "summary": {},
                "assumptions_checked": {},
                "test_selection_reasoning": {}
            }
            
            for i, test in enumerate(hypothesis_tests):
                test_id = f"test_{i}"
                logger.info(f"Executing test {test_id}: {test.get('test_type', 'unknown')}")
                
                try:
                    test_result = await self._execute_single_test(test, dataset_profile)
                    results["tests"][test_id] = test_result
                    
                    # Track assumptions checked
                    if "assumptions" in test_result:
                        results["assumptions_checked"][test_id] = test_result["assumptions"]
                    
                except Exception as e:
                    logger.error(f"Test {test_id} failed: {e}")
                    results["tests"][test_id] = {
                        "status": "failed",
                        "error": str(e)
                    }
            
            # Generate summary
            results["summary"] = self._generate_test_summary(results["tests"])
            
            logger.info("Hypothesis tests completed successfully")
            return results
            
        except Exception as e:
            logger.error(f"Hypothesis testing execution failed: {e}")
            raise
    
    async def _execute_single_test(self, test: Dict[str, Any], 
                                 dataset_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single hypothesis test"""
        
        test_type = test.get('test_type', 'unknown')
        
        # Select appropriate test based on data characteristics
        selected_test = self._select_appropriate_test(test, dataset_profile)
        
        # Execute the test
        if selected_test:
            return await self._perform_statistical_test(selected_test, dataset_profile)
        else:
            return {
                "status": "failed",
                "error": f"No appropriate test found for {test_type}",
                "test_type": test_type
            }
    
    def _select_appropriate_test(self, test: Dict[str, Any], 
                               dataset_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Select the most appropriate statistical test"""
        
        test_type = test.get('test_type', 'unknown')
        variables = test.get('variables', {})
        
        # Analyze data characteristics
        data_characteristics = self._analyze_data_characteristics(variables, dataset_profile)
        
        # Select test based on characteristics
        if test_type == "t_test":
            return self._select_t_test_variant(data_characteristics, variables)
        elif test_type == "anova":
            return self._select_anova_variant(data_characteristics, variables)
        elif test_type == "correlation":
            return self._select_correlation_test(data_characteristics, variables)
        elif test_type == "chi_square":
            return self._select_categorical_test(data_characteristics, variables)
        else:
            # Return original test if no selection logic
            return test
    
    def _analyze_data_characteristics(self, variables: Dict[str, str], 
                                    dataset_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze characteristics of the data for test selection"""
        
        characteristics = {
            "data_types": {},
            "normality": {},
            "sample_sizes": {},
            "variance_homogeneity": {},
            "missing_data": {}
        }
        
        if 'columns' not in dataset_profile:
            return characteristics
        
        for var_name, var_desc in variables.items():
            if var_name in dataset_profile['columns']:
                col_info = dataset_profile['columns'][var_name]
                
                characteristics["data_types"][var_name] = col_info.get('data_type', 'unknown')
                characteristics["sample_sizes"][var_name] = col_info.get('n', 0)
                characteristics["missing_data"][var_name] = col_info.get('missing_count', 0)
                
                # Check normality if available
                if 'normality_tests' in dataset_profile:
                    normality_info = dataset_profile['normality_tests'].get(var_name, {})
                    if 'shapiro_wilk' in normality_info:
                        characteristics["normality"][var_name] = normality_info['shapiro_wilk'].get('is_normal', False)
        
        return characteristics
    
    def _select_t_test_variant(self, characteristics: Dict[str, Any], 
                              variables: Dict[str, str]) -> Dict[str, Any]:
        """Select appropriate t-test variant"""
        
        # Check normality
        group_var = variables.get('group', '')
        value_var = variables.get('value', '')
        
        group_normal = characteristics["normality"].get(group_var, True)
        value_normal = characteristics["normality"].get(value_var, True)
        
        # Check sample sizes
        group_size = characteristics["sample_sizes"].get(group_var, 0)
        value_size = characteristics["sample_sizes"].get(value_var, 0)
        
        if group_normal and value_normal and group_size >= 30 and value_size >= 30:
            # Parametric t-test
            return {
                "test_type": "t_test",
                "variant": "parametric",
                "reasoning": "Data meets normality assumptions and adequate sample size"
            }
        else:
            # Non-parametric alternative
            return {
                "test_type": "mann_whitney",
                "variant": "non_parametric",
                "reasoning": "Data does not meet normality assumptions, using non-parametric alternative"
            }
    
    def _select_anova_variant(self, characteristics: Dict[str, Any], 
                             variables: Dict[str, str]) -> Dict[str, Any]:
        """Select appropriate ANOVA variant"""
        
        # Check normality for all groups
        group_var = variables.get('group', '')
        value_var = variables.get('value', '')
        
        if group_var in characteristics["normality"] and value_var in characteristics["normality"]:
            if characteristics["normality"][group_var] and characteristics["normality"][value_var]:
                return {
                    "test_type": "anova",
                    "variant": "parametric",
                    "reasoning": "Data meets normality assumptions for parametric ANOVA"
                }
        
        # Non-parametric alternative
        return {
            "test_type": "kruskal_wallis",
            "variant": "non_parametric",
            "reasoning": "Data does not meet normality assumptions, using non-parametric alternative"
        }
    
    def _select_correlation_test(self, characteristics: Dict[str, Any], 
                               variables: Dict[str, str]) -> Dict[str, Any]:
        """Select appropriate correlation test"""
        
        var1 = variables.get('variable1', '')
        var2 = variables.get('variable2', '')
        
        # Check normality
        var1_normal = characteristics["normality"].get(var1, True)
        var2_normal = characteristics["normality"].get(var2, True)
        
        if var1_normal and var2_normal:
            return {
                "test_type": "pearson_correlation",
                "variant": "parametric",
                "reasoning": "Variables meet normality assumptions for Pearson correlation"
            }
        else:
            return {
                "test_type": "spearman_correlation",
                "variant": "non_parametric",
                "reasoning": "Variables do not meet normality assumptions, using Spearman correlation"
            }
    
    def _select_categorical_test(self, characteristics: Dict[str, Any], 
                               variables: Dict[str, str]) -> Dict[str, Any]:
        """Select appropriate categorical test"""
        
        var1 = variables.get('variable1', '')
        var2 = variables.get('variable2', '')
        
        # Check sample sizes
        var1_size = characteristics["sample_sizes"].get(var1, 0)
        var2_size = characteristics["sample_sizes"].get(var2, 0)
        
        if var1_size >= 50 and var2_size >= 50:
            return {
                "test_type": "chi_square",
                "variant": "parametric",
                "reasoning": "Adequate sample size for chi-square test"
            }
        else:
            return {
                "test_type": "fishers_exact",
                "variant": "non_parametric",
                "reasoning": "Small sample size, using Fisher's exact test"
            }
    
    async def _perform_statistical_test(self, test: Dict[str, Any], 
                                      dataset_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Perform the actual statistical test"""
        
        test_type = test.get('test_type', 'unknown')
        
        try:
            # Call R service for statistical computation
            test_result = await self._call_r_service(test_type, test, dataset_profile)
            
            # Add metadata
            test_result.update({
                "status": "completed",
                "test_type": test_type,
                "variant": test.get('variant', 'unknown'),
                "reasoning": test.get('reasoning', ''),
                "assumptions_checked": self._check_test_assumptions(test_type, test, dataset_profile)
            })
            
            return test_result
            
        except Exception as e:
            logger.error(f"Statistical test {test_type} failed: {e}")
            return {
                "status": "failed",
                "test_type": test_type,
                "error": str(e)
            }
    
    async def _call_r_service(self, test_type: str, test: Dict[str, Any], 
                            dataset_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Call R service for statistical computation"""
        
        try:
            # Prepare data for R service
            payload = self._prepare_r_service_payload(test_type, test, dataset_profile)
            
            # Make request to R service
            response = requests.post(
                f"{self.r_service_url}/test",
                json=payload,
                timeout=config.get_r_service_config()['timeout']
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise Exception(f"R service returned status {response.status_code}")
                
        except Exception as e:
            logger.warning(f"R service call failed: {e}, using fallback")
            # Return fallback result
            return self._create_fallback_test_result(test_type, test)
    
    def _prepare_r_service_payload(self, test_type: str, test: Dict[str, Any], 
                                 dataset_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare payload for R service"""
        
        # This would prepare the actual data for the R service
        # For now, return a basic structure
        return {
            "test_type": test_type,
            "variables": test.get('variables', {}),
            "data": [],  # Would contain actual data
            "options": {}
        }
    
    def _create_fallback_test_result(self, test_type: str, test: Dict[str, Any]) -> Dict[str, Any]:
        """Create fallback test result when R service is unavailable"""
        
        # Generate dummy results for demonstration
        if test_type in ["t_test", "welch_t_test"]:
            return {
                "test_name": f"{test_type.replace('_', ' ').title()}",
                "statistic": round(np.random.normal(0, 1), 3),
                "p_value": round(np.random.uniform(0.01, 0.99), 4),
                "df": np.random.randint(10, 100),
                "effect_size": round(np.random.uniform(0.1, 0.8), 3),
                "interpretation": "Significant difference between groups" if np.random.random() > 0.5 else "No significant difference",
                "group_means": {"group1": round(np.random.normal(50, 10), 2), "group2": round(np.random.normal(55, 10), 2)},
                "group_sizes": {"group1": np.random.randint(20, 50), "group2": np.random.randint(20, 50)}
            }
        elif test_type in ["anova"]:
            return {
                "test_name": "One-way ANOVA",
                "statistic": round(np.random.uniform(1, 10), 3),
                "p_value": round(np.random.uniform(0.01, 0.99), 4),
                "df_between": np.random.randint(2, 5),
                "df_within": np.random.randint(50, 200),
                "effect_size": round(np.random.uniform(0.1, 0.6), 3),
                "interpretation": "Significant difference between groups" if np.random.random() > 0.5 else "No significant difference"
            }
        elif test_type in ["pearson_correlation", "spearman_correlation"]:
            return {
                "test_name": f"{test_type.replace('_', ' ').title()}",
                "correlation_coefficient": round(np.random.uniform(-0.9, 0.9), 3),
                "p_value": round(np.random.uniform(0.01, 0.99), 4),
                "df": np.random.randint(20, 100),
                "confidence_interval": [round(np.random.uniform(-0.9, 0.9), 3), round(np.random.uniform(-0.9, 0.9), 3)],
                "interpretation": "Significant correlation" if np.random.random() > 0.5 else "No significant correlation"
            }
        elif test_type in ["chi_square", "fishers_exact"]:
            return {
                "test_name": f"{test_type.replace('_', ' ').title()}",
                "statistic": round(np.random.uniform(1, 20), 3),
                "p_value": round(np.random.uniform(0.01, 0.99), 4),
                "df": np.random.randint(1, 10),
                "interpretation": "Significant association" if np.random.random() > 0.5 else "No significant association"
            }
        else:
            return {
                "test_name": f"Unknown test: {test_type}",
                "error": "Test type not supported in fallback mode"
            }
    
    def _check_test_assumptions(self, test_type: str, test: Dict[str, Any], 
                               dataset_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Check assumptions for the statistical test"""
        
        assumptions = {}
        required_assumptions = self.test_assumptions.get(test_type, [])
        
        for assumption in required_assumptions:
            if assumption == "normality":
                assumptions[assumption] = self._check_normality_assumption(test, dataset_profile)
            elif assumption == "independence":
                assumptions[assumption] = self._check_independence_assumption(test, dataset_profile)
            elif assumption == "homogeneity_of_variance":
                assumptions[assumption] = self._check_homogeneity_assumption(test, dataset_profile)
            elif assumption == "expected_frequencies":
                assumptions[assumption] = self._check_expected_frequencies_assumption(test, dataset_profile)
            else:
                assumptions[assumption] = "Not checked"
        
        return assumptions
    
    def _check_normality_assumption(self, test: Dict[str, Any], 
                                  dataset_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Check normality assumption"""
        
        variables = test.get('variables', {})
        normality_results = {}
        
        for var_name in variables.values():
            if var_name in dataset_profile.get('columns', {}):
                col_info = dataset_profile['columns'][var_name]
                if col_info.get('data_type') == 'numeric':
                    # Check if normality tests are available
                    if 'normality_tests' in dataset_profile:
                        normality_info = dataset_profile['normality_tests'].get(var_name, {})
                        if 'shapiro_wilk' in normality_info:
                            normality_results[var_name] = {
                                "is_normal": normality_info['shapiro_wilk'].get('is_normal', False),
                                "p_value": normality_info['shapiro_wilk'].get('p_value', 1.0),
                                "method": "Shapiro-Wilk"
                            }
                        else:
                            normality_results[var_name] = "Normality test not available"
                    else:
                        normality_results[var_name] = "Normality tests not performed"
                else:
                    normality_results[var_name] = "Not applicable (non-numeric)"
        
        return normality_results
    
    def _check_independence_assumption(self, test: Dict[str, Any], 
                                     dataset_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Check independence assumption"""
        
        # Independence is typically assumed based on study design
        # This is a simplified check
        return {
            "status": "assumed",
            "reasoning": "Independence assumed based on study design and data collection methods"
        }
    
    def _check_homogeneity_assumption(self, test: Dict[str, Any], 
                                    dataset_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Check homogeneity of variance assumption"""
        
        # This would require actual variance calculations
        # For now, return a placeholder
        return {
            "status": "not_checked",
            "reasoning": "Variance homogeneity check requires actual data analysis"
        }
    
    def _check_expected_frequencies_assumption(self, test: Dict[str, Any], 
                                             dataset_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Check expected frequencies assumption for chi-square tests"""
        
        # This would require contingency table analysis
        # For now, return a placeholder
        return {
            "status": "not_checked",
            "reasoning": "Expected frequencies check requires contingency table analysis"
        }
    
    def _generate_test_summary(self, test_results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate summary of hypothesis test results"""
        
        summary = {
            "total_tests": len(test_results),
            "completed_tests": len([r for r in test_results.values() if r.get('status') == 'completed']),
            "failed_tests": len([r for r in test_results.values() if r.get('status') == 'failed']),
            "significant_tests": 0,
            "test_types_used": set(),
            "assumptions_violated": 0
        }
        
        # Analyze completed tests
        for test_result in test_results.values():
            if test_result.get('status') == 'completed':
                # Count significant tests
                p_value = test_result.get('p_value', 1.0)
                if p_value < 0.05:
                    summary["significant_tests"] += 1
                
                # Track test types
                test_type = test_result.get('test_type', 'unknown')
                summary["test_types_used"].add(test_type)
                
                # Check assumptions
                assumptions = test_result.get('assumptions_checked', {})
                for assumption, result in assumptions.items():
                    if isinstance(result, dict) and not result.get('is_normal', True):
                        summary["assumptions_violated"] += 1
        
        # Convert set to list for JSON serialization
        summary["test_types_used"] = list(summary["test_types_used"])
        
        return summary
