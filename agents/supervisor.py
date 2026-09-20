import json
import logging
from typing import Dict, Any, List, Optional
import asyncio
import requests
from pydantic import BaseModel, Field
import re

from utils.logger import get_logger
from utils.config import config

logger = get_logger(__name__)

class AnalysisTask(BaseModel):
    """Represents a single analysis task"""
    task_type: str = Field(..., description="Type of analysis task")
    description: str = Field(..., description="Description of what this task does")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Parameters for the task")
    dependencies: List[str] = Field(default_factory=list, description="Task IDs this depends on")
    estimated_time: int = Field(default=30, description="Estimated time in seconds")
    priority: int = Field(default=1, description="Priority level (1=high, 5=low)")

class HypothesisTest(BaseModel):
    """Represents a hypothesis test to be performed"""
    test_type: str = Field(..., description="Type of statistical test")
    variables: Dict[str, str] = Field(..., description="Variables involved in the test")
    assumptions: List[str] = Field(default_factory=list, description="Assumptions to check")
    description: str = Field(..., description="Description of the test")
    expected_outputs: List[str] = Field(default_factory=list, description="Expected outputs")

class ModelingTask(BaseModel):
    """Represents a modeling task"""
    model_type: str = Field(..., description="Type of model to build")
    target_variable: str = Field(..., description="Target variable for prediction")
    feature_variables: List[str] = Field(default_factory=list, description="Feature variables")
    model_parameters: Dict[str, Any] = Field(default_factory=dict, description="Model parameters")
    validation_method: str = Field(default="cross_validation", description="Validation method")

class AnalysisPlan(BaseModel):
    """Complete analysis plan"""
    dataset_profile: Dict[str, Any] = Field(..., description="Profile of the dataset")
    eda_tasks: List[AnalysisTask] = Field(default_factory=list, description="Exploratory data analysis tasks")
    hypothesis_tests: List[HypothesisTest] = Field(default_factory=list, description="Hypothesis tests to perform")
    modeling_tasks: List[ModelingTask] = Field(default_factory=list, description="Modeling tasks")
    report_sections: List[str] = Field(default_factory=list, description="Sections to include in report")
    execution_order: List[str] = Field(default_factory=list, description="Order of task execution")
    estimated_total_time: int = Field(default=300, description="Estimated total time in seconds")

class SupervisorAgent:
    """Supervisor agent that plans and coordinates analysis workflow"""
    
    def __init__(self):
        self.ollama_url = config.get_ollama_config()['url']
        self.model_name = config.get_ollama_config()['model']
        self.timeout = config.get_ollama_config()['timeout']
        
        # Statistical knowledge base
        self.test_selection_rules = self._initialize_test_rules()
        self.model_selection_rules = self._initialize_model_rules()
        
        logger.info("Supervisor Agent initialized")
    
    def _initialize_test_rules(self) -> Dict[str, Dict[str, Any]]:
        """Initialize rules for test selection"""
        return {
            "two_group_comparison": {
                "description": "Compare two groups on continuous outcome",
                "requirements": ["continuous_outcome", "categorical_group", "two_groups"],
                "tests": ["t_test", "mann_whitney"],
                "assumptions": ["normality", "independence", "homogeneity_of_variance"]
            },
            "multiple_group_comparison": {
                "description": "Compare multiple groups on continuous outcome",
                "requirements": ["continuous_outcome", "categorical_group", "multiple_groups"],
                "tests": ["anova", "kruskal_wallis"],
                "assumptions": ["normality", "independence", "homogeneity_of_variance"]
            },
            "correlation_analysis": {
                "description": "Analyze relationship between two continuous variables",
                "requirements": ["continuous_variable1", "continuous_variable2"],
                "tests": ["pearson", "spearman"],
                "assumptions": ["linearity", "normality", "homoscedasticity"]
            },
            "categorical_association": {
                "description": "Analyze association between categorical variables",
                "requirements": ["categorical_variable1", "categorical_variable2"],
                "tests": ["chi_square", "fishers_exact"],
                "assumptions": ["independence", "expected_frequencies"]
            },
            "proportion_comparison": {
                "description": "Compare proportions between groups",
                "requirements": ["proportion_data", "categorical_group"],
                "tests": ["proportion_test", "chi_square"],
                "assumptions": ["independence", "sample_size"]
            }
        }
    
    def _initialize_model_rules(self) -> Dict[str, Dict[str, Any]]:
        """Initialize rules for model selection"""
        return {
            "linear_regression": {
                "description": "Predict continuous outcome from continuous features",
                "requirements": ["continuous_target", "continuous_features"],
                "assumptions": ["linearity", "normality", "homoscedasticity", "independence"],
                "validation": ["residual_analysis", "vif_check", "normality_test"]
            },
            "logistic_regression": {
                "description": "Predict categorical outcome from features",
                "requirements": ["categorical_target", "features"],
                "assumptions": ["linearity", "independence", "no_multicollinearity"],
                "validation": ["hosmer_lemeshow", "vif_check", "classification_metrics"]
            },
            "time_series": {
                "description": "Analyze time-dependent data",
                "requirements": ["time_index", "continuous_values"],
                "assumptions": ["stationarity", "independence"],
                "validation": ["acf_pacf", "stationarity_tests", "residual_analysis"]
            }
        }
    
    async def create_plan(self, dataset_info: Dict[str, Any]) -> AnalysisPlan:
        """Create comprehensive analysis plan using LLM reasoning"""
        
        try:
            logger.info("Creating analysis plan for dataset")
            
            # First, create a basic plan using rules
            basic_plan = self._create_basic_plan(dataset_info)
            
            # Enhance with LLM reasoning
            enhanced_plan = await self._enhance_plan_with_llm(basic_plan, dataset_info)
            
            # Validate and finalize plan
            final_plan = self._finalize_plan(enhanced_plan)
            
            logger.info(f"Analysis plan created with {len(final_plan.eda_tasks)} EDA tasks, "
                       f"{len(final_plan.hypothesis_tests)} hypothesis tests, "
                       f"{len(final_plan.modeling_tasks)} modeling tasks")
            
            return final_plan
            
        except Exception as e:
            logger.error(f"Failed to create analysis plan: {str(e)}")
            # Return fallback plan
            return self._create_fallback_plan(dataset_info)
    
    def _create_basic_plan(self, dataset_info: Dict[str, Any]) -> AnalysisPlan:
        """Create basic plan using rule-based approach"""
        
        plan = AnalysisPlan(dataset_profile=dataset_info)
        
        # Add EDA tasks
        plan.eda_tasks = self._create_eda_tasks(dataset_info)
        
        # Add hypothesis tests
        plan.hypothesis_tests = self._create_hypothesis_tests(dataset_info)
        
        # Add modeling tasks
        plan.modeling_tasks = self._create_modeling_tasks(dataset_info)
        
        # Add report sections
        plan.report_sections = [
            "executive_summary",
            "data_overview",
            "exploratory_analysis",
            "statistical_tests",
            "modeling_results",
            "conclusions",
            "recommendations"
        ]
        
        return plan
    
    def _create_eda_tasks(self, dataset_info: Dict[str, Any]) -> List[AnalysisTask]:
        """Create EDA tasks based on data characteristics"""
        
        tasks = []
        
        # Basic data overview
        tasks.append(AnalysisTask(
            task_type="data_overview",
            description="Generate basic data overview and summary statistics",
            parameters={"include_missing": True, "include_types": True},
            estimated_time=15,
            priority=1
        ))
        
        # Distribution analysis for numeric variables
        if 'columns' in dataset_info:
            numeric_cols = [col for col, info in dataset_info['columns'].items() 
                           if info.get('data_type') == 'numeric']
            
            if numeric_cols:
                tasks.append(AnalysisTask(
                    task_type="distribution_analysis",
                    description="Analyze distributions of numeric variables",
                    parameters={"variables": numeric_cols, "include_outliers": True},
                    estimated_time=20,
                    priority=2
                ))
        
        # Correlation analysis
        if 'columns' in dataset_info:
            numeric_cols = [col for col, info in dataset_info['columns'].items() 
                           if info.get('data_type') == 'numeric']
            
            if len(numeric_cols) >= 2:
                tasks.append(AnalysisTask(
                    task_type="correlation_analysis",
                    description="Analyze correlations between numeric variables",
                    parameters={"variables": numeric_cols, "method": "pearson"},
                    estimated_time=25,
                    priority=3
                ))
        
        # Missing data analysis
        if dataset_info.get('data_quality', {}).get('total_missing', 0) > 0:
            tasks.append(AnalysisTask(
                task_type="missing_data_analysis",
                description="Analyze patterns in missing data",
                parameters={"include_visualization": True},
                estimated_time=20,
                priority=2
            ))
        
        return tasks
    
    def _create_hypothesis_tests(self, dataset_info: Dict[str, Any]) -> List[HypothesisTest]:
        """Create hypothesis tests based on data characteristics"""
        
        tests = []
        
        if 'columns' not in dataset_info:
            return tests
        
        columns = dataset_info['columns']
        numeric_cols = [col for col, info in columns.items() 
                       if info.get('data_type') == 'numeric']
        categorical_cols = [col for col, info in columns.items() 
                           if info.get('data_type') == 'categorical']
        
        # Two-group comparison tests
        if len(numeric_cols) >= 1 and len(categorical_cols) >= 1:
            # Find binary categorical variables
            binary_cats = [col for col in categorical_cols 
                          if columns[col].get('unique_count', 0) == 2]
            
            if binary_cats and numeric_cols:
                for cat_col in binary_cats[:2]:  # Limit to first 2 binary variables
                    for num_col in numeric_cols[:2]:  # Limit to first 2 numeric variables
                        tests.append(HypothesisTest(
                            test_type="t_test",
                            variables={"group": cat_col, "outcome": num_col},
                            assumptions=["normality", "independence", "homogeneity_of_variance"],
                            description=f"Compare {num_col} between groups defined by {cat_col}",
                            expected_outputs=["test_statistic", "p_value", "effect_size", "confidence_interval"]
                        ))
        
        # Correlation tests
        if len(numeric_cols) >= 2:
            # Test correlation between first two numeric variables
            tests.append(HypothesisTest(
                test_type="pearson_correlation",
                variables={"variable1": numeric_cols[0], "variable2": numeric_cols[1]},
                assumptions=["linearity", "normality", "homoscedasticity"],
                description=f"Test correlation between {numeric_cols[0]} and {numeric_cols[1]}",
                expected_outputs=["correlation_coefficient", "p_value", "confidence_interval"]
            ))
        
        # Chi-square test for categorical variables
        if len(categorical_cols) >= 2:
            tests.append(HypothesisTest(
                test_type="chi_square",
                variables={"variable1": categorical_cols[0], "variable2": categorical_cols[1]},
                assumptions=["independence", "expected_frequencies"],
                description=f"Test association between {categorical_cols[0]} and {categorical_cols[1]}",
                expected_outputs=["chi_square_statistic", "p_value", "degrees_of_freedom"]
            ))
        
        return tests
    
    def _create_modeling_tasks(self, dataset_info: Dict[str, Any]) -> List[ModelingTask]:
        """Create modeling tasks based on data characteristics"""
        
        tasks = []
        
        if 'columns' not in dataset_info:
            return tasks
        
        columns = dataset_info['columns']
        numeric_cols = [col for col, info in columns.items() 
                       if info.get('data_type') == 'numeric']
        categorical_cols = [col for col, info in columns.items() 
                           if info.get('data_type') == 'categorical']
        
        # Linear regression
        if len(numeric_cols) >= 2:
            # Use first numeric variable as target, others as features
            target = numeric_cols[0]
            features = numeric_cols[1:min(4, len(numeric_cols))]  # Limit to 3 features
            
            tasks.append(ModelingTask(
                model_type="linear_regression",
                target_variable=target,
                feature_variables=features,
                model_parameters={"fit_intercept": True, "normalize": False},
                validation_method="cross_validation"
            ))
        
        # Logistic regression
        if len(categorical_cols) >= 1 and len(numeric_cols) >= 1:
            # Find binary categorical variable for target
            binary_cats = [col for col in categorical_cols 
                          if columns[col].get('unique_count', 0) == 2]
            
            if binary_cats and numeric_cols:
                target = binary_cats[0]
                features = numeric_cols[:min(3, len(numeric_cols))]  # Limit to 3 features
                
                tasks.append(ModelingTask(
                    model_type="logistic_regression",
                    target_variable=target,
                    feature_variables=features,
                    model_parameters={"max_iter": 1000},
                    validation_method="stratified_cross_validation"
                ))
        
        return tasks
    
    async def _enhance_plan_with_llm(self, basic_plan: AnalysisPlan, 
                                    dataset_info: Dict[str, Any]) -> AnalysisPlan:
        """Enhance the basic plan using LLM reasoning"""
        
        try:
            # Create prompt for LLM
            prompt = self._build_planning_prompt(basic_plan, dataset_info)
            
            # Get LLM response
            response = await self._get_llm_response(prompt)
            
            # Parse and integrate LLM suggestions
            enhanced_plan = self._integrate_llm_suggestions(basic_plan, response)
            
            return enhanced_plan
            
        except Exception as e:
            logger.warning(f"LLM enhancement failed: {e}, using basic plan")
            return basic_plan
    
    def _build_planning_prompt(self, plan: AnalysisPlan, 
                              dataset_info: Dict[str, Any]) -> str:
        """Build prompt for LLM planning"""
        
        prompt = f"""
        You are an expert statistical analyst. Review this analysis plan for a dataset and suggest improvements.
        
        Dataset Information:
        - Shape: {dataset_info.get('shape', 'Unknown')}
        - Data types: {list(dataset_info.get('columns', {}).keys())}
        - Missing data: {dataset_info.get('data_quality', {}).get('missing_percentage', 0):.1f}%
        
        Current Analysis Plan:
        - EDA Tasks: {len(plan.eda_tasks)} tasks
        - Hypothesis Tests: {len(plan.hypothesis_tests)} tests
        - Modeling Tasks: {len(plan.modeling_tasks)} models
        
        Suggest improvements in this JSON format:
        {{
            "additional_eda_tasks": [
                {{
                    "task_type": "task_name",
                    "description": "what this task does",
                    "priority": 1-5
                }}
            ],
            "additional_tests": [
                {{
                    "test_type": "test_name",
                    "variables": {{"var1": "description", "var2": "description"}},
                    "reasoning": "why this test is appropriate"
                }}
            ],
            "additional_models": [
                {{
                    "model_type": "model_name",
                    "target": "target_variable",
                    "features": ["feature1", "feature2"],
                    "reasoning": "why this model is appropriate"
                }}
            ],
            "analysis_priorities": ["priority1", "priority2", "priority3"],
            "potential_issues": ["issue1", "issue2"],
            "recommendations": ["rec1", "rec2"]
        }}
        
        Focus on:
        1. Missing important analyses
        2. Inappropriate test/model choices
        3. Data quality concerns
        4. Analysis order optimization
        """
        
        return prompt
    
    async def _get_llm_response(self, prompt: str) -> str:
        """Get response from Ollama LLM"""
        
        try:
            # Use Ollama API
            payload = {
                "model": self.model_name,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.1,  # Low temperature for consistent output
                    "top_p": 0.9,
                    "max_tokens": 2000
                }
            }
            
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json=payload,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get('response', '')
            else:
                raise Exception(f"Ollama API error: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Failed to get LLM response: {e}")
            raise
    
    def _integrate_llm_suggestions(self, plan: AnalysisPlan, 
                                  llm_response: str) -> AnalysisPlan:
        """Integrate LLM suggestions into the plan"""
        
        try:
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', llm_response, re.DOTALL)
            if not json_match:
                return plan
            
            suggestions = json.loads(json_match.group())
            
            # Add additional EDA tasks
            if 'additional_eda_tasks' in suggestions:
                for task_info in suggestions['additional_eda_tasks']:
                    task = AnalysisTask(
                        task_type=task_info.get('task_type', 'custom_task'),
                        description=task_info.get('description', ''),
                        priority=task_info.get('priority', 3)
                    )
                    plan.eda_tasks.append(task)
            
            # Add additional hypothesis tests
            if 'additional_tests' in suggestions:
                for test_info in suggestions['additional_tests']:
                    test = HypothesisTest(
                        test_type=test_info.get('test_type', 'custom_test'),
                        variables=test_info.get('variables', {}),
                        description=test_info.get('reasoning', ''),
                        expected_outputs=["test_statistic", "p_value"]
                    )
                    plan.hypothesis_tests.append(test)
            
            # Add additional modeling tasks
            if 'additional_models' in suggestions:
                for model_info in suggestions['additional_models']:
                    model = ModelingTask(
                        model_type=model_info.get('model_type', 'custom_model'),
                        target_variable=model_info.get('target', ''),
                        feature_variables=model_info.get('features', []),
                        description=model_info.get('reasoning', '')
                    )
                    plan.modeling_tasks.append(model)
            
            # Update report sections if needed
            if 'analysis_priorities' in suggestions:
                plan.report_sections.insert(0, "analysis_priorities")
            
            logger.info("Successfully integrated LLM suggestions")
            
        except Exception as e:
            logger.warning(f"Failed to integrate LLM suggestions: {e}")
        
        return plan
    
    def _finalize_plan(self, plan: AnalysisPlan) -> AnalysisPlan:
        """Finalize and validate the analysis plan"""
        
        # Create execution order
        execution_order = []
        
        # EDA tasks first
        for i, task in enumerate(plan.eda_tasks):
            execution_order.append(f"eda_{i}")
        
        # Hypothesis tests
        for i, test in enumerate(plan.hypothesis_tests):
            execution_order.append(f"test_{i}")
        
        # Modeling tasks
        for i, model in enumerate(plan.modeling_tasks):
            execution_order.append(f"model_{i}")
        
        plan.execution_order = execution_order
        
        # Calculate estimated time
        total_time = sum(task.estimated_time for task in plan.eda_tasks)
        total_time += len(plan.hypothesis_tests) * 45  # 45 seconds per test
        total_time += len(plan.modeling_tasks) * 60   # 60 seconds per model
        total_time += 120  # Report generation
        
        plan.estimated_total_time = min(total_time, config.MAX_ANALYSIS_TIME)
        
        return plan
    
    def _create_fallback_plan(self, dataset_info: Dict[str, Any]) -> AnalysisPlan:
        """Create a basic fallback plan if everything else fails"""
        
        logger.info("Creating fallback analysis plan")
        
        return AnalysisPlan(
            dataset_profile=dataset_info,
            eda_tasks=[
                AnalysisTask(
                    task_type="basic_summary",
                    description="Generate basic summary statistics",
                    priority=1
                )
            ],
            hypothesis_tests=[],
            modeling_tasks=[],
            report_sections=["summary", "basic_analysis"],
            execution_order=["eda_0"],
            estimated_total_time=60
        )
    
    async def validate_plan(self, plan: AnalysisPlan) -> Dict[str, Any]:
        """Validate the analysis plan for feasibility"""
        
        validation_results = {
            "is_valid": True,
            "warnings": [],
            "errors": [],
            "suggestions": []
        }
        
        # Check if plan is too long
        if plan.estimated_total_time > config.MAX_ANALYSIS_TIME:
            validation_results["warnings"].append(
                f"Plan estimated time ({plan.estimated_total_time}s) exceeds limit ({config.MAX_ANALYSIS_TIME}s)"
            )
        
        # Check for missing dependencies
        if not plan.eda_tasks:
            validation_results["warnings"].append("No EDA tasks specified")
        
        # Check for appropriate test selection
        for test in plan.hypothesis_tests:
            if test.test_type not in ["t_test", "anova", "pearson_correlation", "chi_square"]:
                validation_results["warnings"].append(f"Unknown test type: {test.test_type}")
        
        # Check for appropriate model selection
        for model in plan.modeling_tasks:
            if model.model_type not in ["linear_regression", "logistic_regression", "time_series"]:
                validation_results["warnings"].append(f"Unknown model type: {model.model_type}")
        
        if validation_results["warnings"]:
            validation_results["is_valid"] = False
        
        return validation_results
