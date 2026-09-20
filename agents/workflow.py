import asyncio
import logging
from typing import Dict, Any, List, Optional
from pathlib import Path
import json
import time

from agents.supervisor import SupervisorAgent
from agents.eda_agent import EDAAgent
from agents.hypothesis_agent import HypothesisAgent
from agents.modeling_agent import ModelingAgent
from reporting.report_generator import ReportGenerator
from utils.logger import get_logger, log_analysis_step

logger = get_logger(__name__)

class AnalysisWorkflow:
    """Main workflow orchestrator for statistical analysis"""
    
    def __init__(self):
        self.supervisor = SupervisorAgent()
        self.eda_agent = EDAAgent()
        self.hypothesis_agent = HypothesisAgent()
        self.modeling_agent = ModelingAgent()
        self.report_generator = ReportGenerator()
        
        logger.info("Analysis Workflow initialized")
    
    async def execute(self, analysis_plan: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the complete analysis workflow"""
        
        try:
            logger.info("Starting analysis workflow execution")
            start_time = time.time()
            
            # Extract plan components
            eda_tasks = analysis_plan.get('eda_tasks', [])
            hypothesis_tests = analysis_plan.get('hypothesis_tests', [])
            modeling_tasks = analysis_plan.get('modeling_tasks', [])
            dataset_profile = analysis_plan.get('dataset_profile', {})
            
            # Execute workflow steps
            results = {
                "workflow_status": "completed",
                "execution_time": 0,
                "eda_results": {},
                "hypothesis_results": {},
                "modeling_results": {},
                "workflow_summary": {},
                "errors": []
            }
            
            # Step 1: Execute EDA tasks
            log_analysis_step("EDA Execution", details={"task_count": len(eda_tasks)})
            if eda_tasks:
                try:
                    eda_results = await self.eda_agent.execute_tasks(eda_tasks, dataset_profile)
                    results["eda_results"] = eda_results
                    logger.info("EDA tasks completed successfully")
                except Exception as e:
                    error_msg = f"EDA execution failed: {str(e)}"
                    logger.error(error_msg)
                    results["errors"].append(error_msg)
                    results["eda_results"] = {"status": "failed", "error": str(e)}
            
            # Step 2: Execute hypothesis tests
            log_analysis_step("Hypothesis Testing", details={"test_count": len(hypothesis_tests)})
            if hypothesis_tests:
                try:
                    hypothesis_results = await self.hypothesis_agent.execute_tests(
                        hypothesis_tests, dataset_profile
                    )
                    results["hypothesis_results"] = hypothesis_results
                    logger.info("Hypothesis tests completed successfully")
                except Exception as e:
                    error_msg = f"Hypothesis testing failed: {str(e)}"
                    logger.error(error_msg)
                    results["errors"].append(error_msg)
                    results["hypothesis_results"] = {"status": "failed", "error": str(e)}
            
            # Step 3: Execute modeling tasks
            log_analysis_step("Modeling", details={"model_count": len(modeling_tasks)})
            if modeling_tasks:
                try:
                    modeling_results = await self.modeling_agent.execute_tasks(
                        modeling_tasks, dataset_profile
                    )
                    results["modeling_results"] = modeling_results
                    logger.info("Modeling tasks completed successfully")
                except Exception as e:
                    error_msg = f"Modeling failed: {str(e)}"
                    logger.error(error_msg)
                    results["errors"].append(error_msg)
                    results["modeling_results"] = {"status": "failed", "error": str(e)}
            
            # Step 4: Generate workflow summary
            results["workflow_summary"] = self._generate_workflow_summary(results)
            results["execution_time"] = time.time() - start_time
            
            logger.info(f"Analysis workflow completed in {results['execution_time']:.2f} seconds")
            return results
            
        except Exception as e:
            logger.error(f"Workflow execution failed: {str(e)}")
            raise
    
    async def generate_report(self, results: Dict[str, Any]) -> str:
        """Generate comprehensive report from analysis results"""
        
        try:
            logger.info("Starting report generation")
            
            # Format results for report generation
            report_data = self._format_results_for_report(results)
            
            # Generate PPTX report
            report_file = self.report_generator.generate_report_from_analysis(report_data)
            
            logger.info(f"Report generated successfully: {report_file}")
            return report_file
            
        except Exception as e:
            logger.error(f"Report generation failed: {str(e)}")
            raise
    
    def _generate_workflow_summary(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate summary of workflow execution"""
        
        summary = {
            "total_tasks": 0,
            "completed_tasks": 0,
            "failed_tasks": 0,
            "total_charts": 0,
            "total_insights": 0,
            "execution_status": "completed"
        }
        
        # Count EDA results
        if "eda_results" in results and isinstance(results["eda_results"], dict):
            eda_results = results["eda_results"]
            if "eda_results" in eda_results:
                summary["total_tasks"] += len(eda_results["eda_results"])
                summary["completed_tasks"] += len([
                    r for r in eda_results["eda_results"].values() 
                    if r.get('status') == 'completed'
                ])
                summary["failed_tasks"] += len([
                    r for r in eda_results["eda_results"].values() 
                    if r.get('status') == 'failed'
                ])
            
            if "charts" in eda_results:
                summary["total_charts"] += len(eda_results["charts"])
            
            if "insights" in eda_results:
                summary["total_insights"] += len(eda_results["insights"])
        
        # Count hypothesis test results
        if "hypothesis_results" in results and isinstance(results["hypothesis_results"], dict):
            hypothesis_results = results["hypothesis_results"]
            if "tests" in hypothesis_results:
                summary["total_tasks"] += len(hypothesis_results["tests"])
                summary["completed_tasks"] += len([
                    t for t in hypothesis_results["tests"].values() 
                    if t.get('status') == 'completed'
                ])
                summary["failed_tasks"] += len([
                    t for t in hypothesis_results["tests"].values() 
                    if t.get('status') == 'failed'
                ])
        
        # Count modeling results
        if "modeling_results" in results and isinstance(results["modeling_results"], dict):
            modeling_results = results["modeling_results"]
            if "models" in modeling_results:
                summary["total_tasks"] += len(modeling_results["models"])
                summary["completed_tasks"] += len([
                    m for m in modeling_results["models"].values() 
                    if m.get('status') == 'completed'
                ])
                summary["failed_tasks"] += len([
                    m for m in modeling_results["models"].values() 
                    if m.get('status') == 'failed'
                ])
        
        # Determine overall status
        if summary["failed_tasks"] > 0:
            summary["execution_status"] = "partial_failure"
        if summary["failed_tasks"] == summary["total_tasks"]:
            summary["execution_status"] = "failed"
        
        return summary
    
    def _format_results_for_report(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Format analysis results for report generation"""
        
        # Extract key information for report
        eda_results = results.get('eda_results', {})
        hypothesis_results = results.get('hypothesis_results', {})
        modeling_results = results.get('modeling_results', {})
        workflow_summary = results.get('workflow_summary', {})
        
        # Create summary
        summary = f"Analysis completed with {workflow_summary.get('completed_tasks', 0)} successful tasks"
        if workflow_summary.get('failed_tasks', 0) > 0:
            summary += f" and {workflow_summary['failed_tasks']} failed tasks"
        
        # Extract methods used
        methods = []
        if eda_results:
            methods.append("Exploratory Data Analysis")
        if hypothesis_results:
            methods.append("Hypothesis Testing")
        if modeling_results:
            methods.append("Statistical Modeling")
        
        # Extract key results
        key_results = {}
        
        # EDA results
        if eda_results and "eda_results" in eda_results:
            for task_id, task_result in eda_results["eda_results"].items():
                if task_result.get('status') == 'completed':
                    key_results[f"EDA_{task_id}"] = {
                        "type": task_result.get('task_type', 'unknown'),
                        "summary": task_result.get('summary', {}),
                        "insights": task_result.get('insights', [])
                    }
        
        # Hypothesis test results
        if hypothesis_results and "tests" in hypothesis_results:
            for test_id, test_result in hypothesis_results["tests"].items():
                if test_result.get('status') == 'completed':
                    key_results[f"Test_{test_id}"] = {
                        "type": test_result.get('test_name', 'unknown'),
                        "p_value": test_result.get('p_value'),
                        "interpretation": test_result.get('interpretation', ''),
                        "effect_size": test_result.get('effect_size')
                    }
        
        # Modeling results
        if modeling_results and "models" in modeling_results:
            for model_id, model_result in modeling_results["models"].items():
                if model_result.get('status') == 'completed':
                    key_results[f"Model_{model_id}"] = {
                        "type": model_result.get('model_type', 'unknown'),
                        "formula": model_result.get('formula', ''),
                        "r_squared": model_result.get('r_squared'),
                        "coefficients": model_result.get('coefficients', {})
                    }
        
        # Generate conclusions
        conclusions = self._generate_conclusions(key_results, workflow_summary)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(key_results, workflow_summary)
        
        # Compile report data
        report_data = {
            "dataset_name": "Statistical Analysis Dataset",
            "summary": summary,
            "methods": methods,
            "results": key_results,
            "conclusions": conclusions,
            "recommendations": recommendations,
            "execution_summary": {
                "total_tasks": workflow_summary.get('total_tasks', 0),
                "completed_tasks": workflow_summary.get('completed_tasks', 0),
                "failed_tasks": workflow_summary.get('failed_tasks', 0),
                "total_charts": workflow_summary.get('total_charts', 0),
                "total_insights": workflow_summary.get('total_insights', 0),
                "execution_time": results.get('execution_time', 0)
            }
        }
        
        return report_data
    
    def _generate_conclusions(self, key_results: Dict[str, Any], 
                            workflow_summary: Dict[str, Any]) -> List[str]:
        """Generate conclusions from analysis results"""
        
        conclusions = []
        
        # Overall execution conclusion
        if workflow_summary.get('execution_status') == 'completed':
            conclusions.append("All analysis tasks completed successfully")
        elif workflow_summary.get('execution_status') == 'partial_failure':
            conclusions.append("Most analysis tasks completed with some failures")
        else:
            conclusions.append("Analysis encountered significant issues")
        
        # EDA conclusions
        eda_tasks = [k for k in key_results.keys() if k.startswith('EDA_')]
        if eda_tasks:
            conclusions.append(f"Exploratory analysis revealed {len(eda_tasks)} key insights about the data")
        
        # Hypothesis test conclusions
        test_tasks = [k for k in key_results.keys() if k.startswith('Test_')]
        if test_tasks:
            significant_tests = [
                k for k in test_tasks 
                if key_results[k].get('p_value', 1) < 0.05
            ]
            conclusions.append(f"Hypothesis testing identified {len(significant_tests)} significant relationships")
        
        # Modeling conclusions
        model_tasks = [k for k in key_results.keys() if k.startswith('Model_')]
        if model_tasks:
            conclusions.append(f"Statistical modeling produced {len(model_tasks)} predictive models")
        
        # Data quality conclusions
        if workflow_summary.get('total_insights', 0) > 0:
            conclusions.append("Data quality assessment provided actionable insights")
        
        return conclusions
    
    def _generate_recommendations(self, key_results: Dict[str, Any], 
                                workflow_summary: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on analysis results"""
        
        recommendations = []
        
        # General recommendations
        if workflow_summary.get('failed_tasks', 0) > 0:
            recommendations.append("Review failed tasks and consider data quality improvements")
        
        if workflow_summary.get('total_charts', 0) > 0:
            recommendations.append("Use generated visualizations for stakeholder presentations")
        
        # EDA recommendations
        eda_tasks = [k for k in key_results.keys() if k.startswith('EDA_')]
        if eda_tasks:
            recommendations.append("Consider deeper investigation of identified data patterns")
        
        # Hypothesis test recommendations
        test_tasks = [k for k in key_results.keys() if k.startswith('Test_')]
        if test_tasks:
            significant_tests = [
                k for k in test_tasks 
                if key_results[k].get('p_value', 1) < 0.05
            ]
            if significant_tests:
                recommendations.append("Focus on significant relationships for further analysis")
            else:
                recommendations.append("Consider larger sample sizes or different variables for hypothesis testing")
        
        # Modeling recommendations
        model_tasks = [k for k in key_results.keys() if k.startswith('Model_')]
        if model_tasks:
            recommendations.append("Validate models with new data and consider ensemble methods")
        
        # Future work recommendations
        recommendations.append("Consider collecting additional data to improve statistical power")
        recommendations.append("Explore advanced modeling techniques for complex relationships")
        
        return recommendations
    
    async def validate_workflow(self, analysis_plan: Dict[str, Any]) -> Dict[str, Any]:
        """Validate that the workflow can execute the analysis plan"""
        
        validation_results = {
            "is_valid": True,
            "warnings": [],
            "errors": [],
            "estimated_time": 0
        }
        
        try:
            # Check if plan has required components
            if not analysis_plan.get('eda_tasks'):
                validation_results["warnings"].append("No EDA tasks specified")
            
            if not analysis_plan.get('hypothesis_tests'):
                validation_results["warnings"].append("No hypothesis tests specified")
            
            if not analysis_plan.get('modeling_tasks'):
                validation_results["warnings"].append("No modeling tasks specified")
            
            # Estimate execution time
            eda_time = sum(task.get('estimated_time', 30) for task in analysis_plan.get('eda_tasks', []))
            test_time = len(analysis_plan.get('hypothesis_tests', [])) * 45  # 45 seconds per test
            model_time = len(analysis_plan.get('modeling_tasks', [])) * 60   # 60 seconds per model
            report_time = 120  # 2 minutes for report generation
            
            total_time = eda_time + test_time + model_time + report_time
            validation_results["estimated_time"] = total_time
            
            # Check if time estimate is reasonable
            if total_time > 600:  # 10 minutes
                validation_results["warnings"].append(f"Estimated execution time ({total_time}s) is quite long")
            
            # Check for any critical errors
            if validation_results["errors"]:
                validation_results["is_valid"] = False
            
        except Exception as e:
            validation_results["errors"].append(f"Validation failed: {str(e)}")
            validation_results["is_valid"] = False
        
        return validation_results
    
    async def get_workflow_status(self) -> Dict[str, Any]:
        """Get current workflow status and capabilities"""
        
        return {
            "status": "ready",
            "capabilities": {
                "eda": "Exploratory Data Analysis",
                "hypothesis_testing": "Statistical Hypothesis Testing",
                "modeling": "Statistical Modeling",
                "reporting": "Automated Report Generation"
            },
            "supported_tests": [
                "t_test", "anova", "pearson_correlation", "chi_square",
                "mann_whitney", "kruskal_wallis", "spearman_correlation"
            ],
            "supported_models": [
                "linear_regression", "logistic_regression", "time_series"
            ],
            "supported_formats": [
                "csv", "xlsx", "xls", "parquet", "json", "txt", "pdf", "png", "jpg", "zip"
            ]
        }
