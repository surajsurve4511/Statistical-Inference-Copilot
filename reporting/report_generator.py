from pptx import Presentation
from pptx.util import Inches
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
from typing import Dict, Any, List, Optional
import io
import base64
from pathlib import Path
import json
import logging

from utils.logger import get_logger

logger = get_logger(__name__)

class ReportGenerator:
    """Generate comprehensive PPTX reports from analysis results"""
    
    def __init__(self):
        self.presentation = None
        self.slide_layouts = None
        self.output_dir = Path("reports")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Mathematical formulas for different tests
        self.formulas = self._initialize_formulas()
        
        # Color scheme
        self.colors = {
            "primary": RGBColor(0, 51, 102),      # Dark blue
            "secondary": RGBColor(51, 102, 153),   # Medium blue
            "accent": RGBColor(255, 153, 0),       # Orange
            "success": RGBColor(0, 153, 0),        # Green
            "warning": RGBColor(255, 204, 0),      # Yellow
            "error": RGBColor(204, 0, 0),          # Red
            "text": RGBColor(51, 51, 51),          # Dark gray
            "light_text": RGBColor(102, 102, 102)  # Light gray
        }
        
        logger.info("Report Generator initialized")
    
    def _initialize_formulas(self) -> Dict[str, Dict[str, str]]:
        """Initialize mathematical formulas for statistical tests"""
        return {
            "t_test": {
                "name": "Independent t-test",
                "formula": "t = (x̄₁ - x̄₂) / √(s₁²/n₁ + s₂²/n₂)",
                "latex": r"t = \frac{\bar{x}_1 - \bar{x}_2}{\sqrt{\frac{s_1^2}{n_1} + \frac{s_2^2}{n_2}}}",
                "description": "Test statistic for comparing two independent groups"
            },
            "anova": {
                "name": "One-way ANOVA",
                "formula": "F = MS_between / MS_within",
                "latex": r"F = \frac{MS_{between}}{MS_{within}}",
                "description": "F-statistic for comparing multiple groups"
            },
            "pearson_correlation": {
                "name": "Pearson Correlation",
                "formula": "r = Σ((x-x̄)(y-ȳ)) / √(Σ(x-x̄)² Σ(y-ȳ)²)",
                "latex": r"r = \frac{\sum(x-\bar{x})(y-\bar{y})}{\sqrt{\sum(x-\bar{x})^2 \sum(y-\bar{y})^2}}",
                "description": "Correlation coefficient between two variables"
            },
            "chi_square": {
                "name": "Chi-square Test",
                "formula": "χ² = Σ((O-E)²/E)",
                "latex": r"\chi^2 = \sum\frac{(O-E)^2}{E}",
                "description": "Test statistic for categorical association"
            },
            "linear_regression": {
                "name": "Linear Regression",
                "formula": "y = β₀ + β₁x₁ + β₂x₂ + ... + ε",
                "latex": r"y = \beta_0 + \beta_1 x_1 + \beta_2 x_2 + \cdots + \varepsilon",
                "description": "Linear regression model equation"
            },
            "logistic_regression": {
                "name": "Logistic Regression",
                "formula": "logit(p) = β₀ + β₁x₁ + β₂x₂ + ...",
                "latex": r"\text{logit}(p) = \beta_0 + \beta_1 x_1 + \beta_2 x_2 + \cdots",
                "description": "Logistic regression model equation"
            }
        }
    
    def generate_report_from_analysis(self, analysis_results: Dict[str, Any]) -> str:
        """Generate complete PPTX report from analysis results"""
        
        try:
            logger.info("Starting report generation")
            
            # Initialize presentation
            self.presentation = Presentation()
            self.slide_layouts = self.presentation.slide_layouts
            
            # Create title slide
            self._create_title_slide(analysis_results)
            
            # Create executive summary
            self._create_executive_summary_slide(analysis_results)
            
            # Create methodology slide
            self._create_methodology_slide(analysis_results)
            
            # Create data overview slide
            self._create_data_overview_slide(analysis_results)
            
            # Create EDA results slides
            self._create_eda_slides(analysis_results)
            
            # Create hypothesis test results slides
            self._create_hypothesis_test_slides(analysis_results)
            
            # Create modeling results slides
            self._create_modeling_slides(analysis_results)
            
            # Create formulas slide
            self._create_formulas_slide(analysis_results)
            
            # Create conclusions slide
            self._create_conclusions_slide(analysis_results)
            
            # Create recommendations slide
            self._create_recommendations_slide(analysis_results)
            
            # Save presentation
            report_filename = f"statistical_report_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.pptx"
            report_path = self.output_dir / report_filename
            
            self.presentation.save(str(report_path))
            
            logger.info(f"Report generated successfully: {report_path}")
            return str(report_path)
            
        except Exception as e:
            logger.error(f"Report generation failed: {str(e)}")
            raise
    
    def _create_title_slide(self, analysis_results: Dict[str, Any]):
        """Create title slide"""
        
        slide = self.presentation.slides.add_slide(self.slide_layouts[0])
        
        # Set title
        title_shape = slide.shapes.title
        title_shape.text = "Statistical Analysis Report"
        title_shape.text_frame.paragraphs[0].font.size = Inches(1.2)
        title_shape.text_frame.paragraphs[0].font.color.rgb = self.colors["primary"]
        
        # Set subtitle
        subtitle_shape = slide.placeholders[1]
        subtitle_shape.text = f"Dataset: {analysis_results.get('dataset_name', 'Statistical Dataset')}"
        subtitle_shape.text_frame.paragraphs[0].font.size = Inches(0.8)
        subtitle_shape.text_frame.paragraphs[0].font.color.rgb = self.colors["secondary"]
        
        # Add metadata
        execution_summary = analysis_results.get('execution_summary', {})
        if execution_summary:
            # Add execution info as text box
            left = Inches(1)
            top = Inches(5)
            width = Inches(8)
            height = Inches(2)
            
            textbox = slide.shapes.add_textbox(left, top, width, height)
            text_frame = textbox.text_frame
            
            p = text_frame.paragraphs[0]
            p.text = f"Analysis completed in {execution_summary.get('execution_time', 0):.1f} seconds"
            p.font.size = Inches(0.6)
            p.font.color.rgb = self.colors["light_text"]
            
            p = text_frame.add_paragraph()
            p.text = f"Tasks: {execution_summary.get('completed_tasks', 0)}/{execution_summary.get('total_tasks', 0)} completed"
            p.font.size = Inches(0.6)
            p.font.color.rgb = self.colors["light_text"]
    
    def _create_executive_summary_slide(self, analysis_results: Dict[str, Any]):
        """Create executive summary slide"""
        
        slide = self.presentation.slides.add_slide(self.slide_layouts[1])
        
        # Set title
        title_shape = slide.shapes.title
        title_shape.text = "Executive Summary"
        title_shape.text_frame.paragraphs[0].font.color.rgb = self.colors["primary"]
        
        # Set content
        content_shape = slide.placeholders[1]
        summary = analysis_results.get('summary', 'Statistical analysis completed successfully.')
        content_shape.text = summary
        
        # Format content
        for paragraph in content_shape.text_frame.paragraphs:
            paragraph.font.size = Inches(0.7)
            paragraph.font.color.rgb = self.colors["text"]
    
    def _create_methodology_slide(self, analysis_results: Dict[str, Any]):
        """Create methodology slide"""
        
        slide = self.presentation.slides.add_slide(self.slide_layouts[1])
        
        # Set title
        title_shape = slide.shapes.title
        title_shape.text = "Methodology"
        title_shape.text_frame.paragraphs[0].font.color.rgb = self.colors["primary"]
        
        # Set content
        content_shape = slide.placeholders[1]
        methods = analysis_results.get('methods', ['Exploratory Data Analysis', 'Hypothesis Testing', 'Statistical Modeling'])
        
        content_text = "The analysis followed these methodological steps:\n\n"
        for i, method in enumerate(methods, 1):
            content_text += f"{i}. {method}\n"
        
        content_shape.text = content_text
        
        # Format content
        for paragraph in content_shape.text_frame.paragraphs:
            paragraph.font.size = Inches(0.7)
            paragraph.font.color.rgb = self.colors["text"]
    
    def _create_data_overview_slide(self, analysis_results: Dict[str, Any]):
        """Create data overview slide"""
        
        slide = self.presentation.slides.add_slide(self.slide_layouts[1])
        
        # Set title
        title_shape = slide.shapes.title
        title_shape.text = "Data Overview"
        title_shape.text_frame.paragraphs[0].font.color.rgb = self.colors["primary"]
        
        # Set content
        content_shape = slide.placeholders[1]
        
        execution_summary = analysis_results.get('execution_summary', {})
        content_text = "Dataset Characteristics:\n\n"
        
        if execution_summary:
            content_text += f"• Total tasks: {execution_summary.get('total_tasks', 0)}\n"
            content_text += f"• Completed tasks: {execution_summary.get('completed_tasks', 0)}\n"
            content_text += f"• Failed tasks: {execution_summary.get('failed_tasks', 0)}\n"
            content_text += f"• Charts generated: {execution_summary.get('total_charts', 0)}\n"
            content_text += f"• Insights generated: {execution_summary.get('total_insights', 0)}\n"
            content_text += f"• Execution time: {execution_summary.get('execution_time', 0):.1f} seconds\n"
        
        content_shape.text = content_text
        
        # Format content
        for paragraph in content_shape.text_frame.paragraphs:
            paragraph.font.size = Inches(0.7)
            paragraph.font.color.rgb = self.colors["text"]
    
    def _create_eda_slides(self, analysis_results: Dict[str, Any]):
        """Create EDA results slides"""
        
        results = analysis_results.get('results', {})
        eda_results = {k: v for k, v in results.items() if k.startswith('EDA_')}
        
        if not eda_results:
            return
        
        # Create main EDA slide
        slide = self.presentation.slides.add_slide(self.slide_layouts[1])
        
        # Set title
        title_shape = slide.shapes.title
        title_shape.text = "Exploratory Data Analysis"
        title_shape.text_frame.paragraphs[0].font.color.rgb = self.colors["primary"]
        
        # Set content
        content_shape = slide.placeholders[1]
        content_text = "EDA Results Summary:\n\n"
        
        for eda_id, eda_result in eda_results.items():
            content_text += f"• {eda_result.get('type', 'Unknown analysis')}\n"
            if 'insights' in eda_result:
                for insight in eda_result['insights'][:2]:  # Limit to 2 insights per EDA
                    content_text += f"  - {insight}\n"
            content_text += "\n"
        
        content_shape.text = content_text
        
        # Format content
        for paragraph in content_shape.text_frame.paragraphs:
            paragraph.font.size = Inches(0.6)
            paragraph.font.color.rgb = self.colors["text"]
    
    def _create_hypothesis_test_slides(self, analysis_results: Dict[str, Any]):
        """Create hypothesis test results slides"""
        
        results = analysis_results.get('results', {})
        test_results = {k: v for k, v in results.items() if k.startswith('Test_')}
        
        if not test_results:
            return
        
        # Create main hypothesis test slide
        slide = self.presentation.slides.add_slide(self.slide_layouts[1])
        
        # Set title
        title_shape = slide.shapes.title
        title_shape.text = "Hypothesis Testing Results"
        title_shape.text_frame.paragraphs[0].font.color.rgb = self.colors["primary"]
        
        # Set content
        content_shape = slide.placeholders[1]
        content_text = "Statistical Test Results:\n\n"
        
        for test_id, test_result in test_results.items():
            test_name = test_result.get('type', 'Unknown test')
            p_value = test_result.get('p_value', 1.0)
            interpretation = test_result.get('interpretation', '')
            
            content_text += f"• {test_name}\n"
            content_text += f"  p-value: {p_value:.4f}\n"
            content_text += f"  Result: {interpretation}\n"
            
            if 'effect_size' in test_result:
                effect_size = test_result['effect_size']
                content_text += f"  Effect size: {effect_size:.3f}\n"
            
            content_text += "\n"
        
        content_shape.text = content_text
        
        # Format content
        for paragraph in content_shape.text_frame.paragraphs:
            paragraph.font.size = Inches(0.6)
            paragraph.font.color.rgb = self.colors["text"]
    
    def _create_modeling_slides(self, analysis_results: Dict[str, Any]):
        """Create modeling results slides"""
        
        results = analysis_results.get('results', {})
        model_results = {k: v for k, v in results.items() if k.startswith('Model_')}
        
        if not model_results:
            return
        
        # Create main modeling slide
        slide = self.presentation.slides.add_slide(self.slide_layouts[1])
        
        # Set title
        title_shape = slide.shapes.title
        title_shape.text = "Statistical Modeling Results"
        title_shape.text_frame.paragraphs[0].font.color.rgb = self.colors["primary"]
        
        # Set content
        content_shape = slide.placeholders[1]
        content_text = "Model Results Summary:\n\n"
        
        for model_id, model_result in model_results.items():
            model_type = model_result.get('type', 'Unknown model')
            formula = model_result.get('formula', '')
            
            content_text += f"• {model_type}\n"
            if formula:
                content_text += f"  Formula: {formula}\n"
            
            # Add performance metrics
            if 'r_squared' in model_result:
                r_squared = model_result['r_squared']
                content_text += f"  R²: {r_squared:.3f}\n"
            
            if 'aic' in model_result:
                aic = model_result['aic']
                content_text += f"  AIC: {aic:.1f}\n"
            
            content_text += "\n"
        
        content_shape.text = content_text
        
        # Format content
        for paragraph in content_shape.text_frame.paragraphs:
            paragraph.font.size = Inches(0.6)
            paragraph.font.color.rgb = self.colors["text"]
    
    def _create_formulas_slide(self, analysis_results: Dict[str, Any]):
        """Create slide with mathematical formulas"""
        
        slide = self.presentation.slides.add_slide(self.slide_layouts[1])
        
        # Set title
        title_shape = slide.shapes.title
        title_shape.text = "Mathematical Formulas"
        title_shape.text_frame.paragraphs[0].font.color.rgb = self.colors["primary"]
        
        # Set content
        content_shape = slide.placeholders[1]
        
        formulas_text = "Key Statistical Formulas:\n\n"
        
        # Add formulas for tests that were performed
        results = analysis_results.get('results', {})
        
        if any(k.startswith('Test_') for k in results.keys()):
            formulas_text += "Hypothesis Tests:\n"
            formulas_text += f"• {self.formulas['t_test']['name']}: {self.formulas['t_test']['formula']}\n"
            formulas_text += f"• {self.formulas['anova']['name']}: {self.formulas['anova']['formula']}\n"
            formulas_text += f"• {self.formulas['pearson_correlation']['name']}: {self.formulas['pearson_correlation']['formula']}\n"
            formulas_text += f"• {self.formulas['chi_square']['name']}: {self.formulas['chi_square']['formula']}\n\n"
        
        if any(k.startswith('Model_') for k in results.keys()):
            formulas_text += "Regression Models:\n"
            formulas_text += f"• {self.formulas['linear_regression']['name']}: {self.formulas['linear_regression']['formula']}\n"
            formulas_text += f"• {self.formulas['logistic_regression']['name']}: {self.formulas['logistic_regression']['formula']}\n\n"
        
        content_shape.text = formulas_text
        
        # Format content
        for paragraph in content_shape.text_frame.paragraphs:
            paragraph.font.size = Inches(0.6)
            paragraph.font.color.rgb = self.colors["text"]
    
    def _create_conclusions_slide(self, analysis_results: Dict[str, Any]):
        """Create conclusions slide"""
        
        slide = self.presentation.slides.add_slide(self.slide_layouts[1])
        
        # Set title
        title_shape = slide.shapes.title
        title_shape.text = "Conclusions"
        title_shape.text_frame.paragraphs[0].font.color.rgb = self.colors["primary"]
        
        # Set content
        content_shape = slide.placeholders[1]
        conclusions = analysis_results.get('conclusions', ['Analysis completed successfully'])
        
        content_text = "Key Conclusions:\n\n"
        for i, conclusion in enumerate(conclusions, 1):
            content_text += f"{i}. {conclusion}\n"
        
        content_shape.text = content_text
        
        # Format content
        for paragraph in content_shape.text_frame.paragraphs:
            paragraph.font.size = Inches(0.7)
            paragraph.font.color.rgb = self.colors["text"]
    
    def _create_recommendations_slide(self, analysis_results: Dict[str, Any]):
        """Create recommendations slide"""
        
        slide = self.presentation.slides.add_slide(self.slide_layouts[1])
        
        # Set title
        title_shape = slide.shapes.title
        title_shape.text = "Recommendations & Next Steps"
        title_shape.text_frame.paragraphs[0].font.color.rgb = self.colors["primary"]
        
        # Set content
        content_shape = slide.placeholders[1]
        recommendations = analysis_results.get('recommendations', ['Continue monitoring and analysis'])
        
        content_text = "Recommendations:\n\n"
        for i, recommendation in enumerate(recommendations, 1):
            content_text += f"{i}. {recommendation}\n"
        
        content_text += "\nNext Steps:\n"
        content_text += "• Validate findings with additional data\n"
        content_text += "• Consider advanced modeling techniques\n"
        content_text += "• Implement monitoring and tracking systems\n"
        content_text += "• Plan follow-up analyses as needed\n"
        
        content_shape.text = content_text
        
        # Format content
        for paragraph in content_shape.text_frame.paragraphs:
            paragraph.font.size = Inches(0.6)
            paragraph.font.color.rgb = self.colors["text"]
    
    def add_chart_to_slide(self, slide, chart_path: str, left: float = 1, top: float = 2, 
                           width: float = 8, height: float = 5):
        """Add a chart image to a slide"""
        
        try:
            if Path(chart_path).exists():
                slide.shapes.add_picture(
                    chart_path, 
                    left=Inches(left), 
                    top=Inches(top), 
                    width=Inches(width), 
                    height=Inches(height)
                )
                return True
        except Exception as e:
            logger.warning(f"Failed to add chart {chart_path}: {e}")
        
        return False
    
    def create_summary_table(self, slide, data: Dict[str, Any], left: float = 1, top: float = 2, 
                           width: float = 8, height: float = 3):
        """Create a summary table on a slide"""
        
        try:
            # Create table shape
            table = slide.shapes.add_table(
                rows=len(data) + 1, 
                cols=2, 
                left=Inches(left), 
                top=Inches(top), 
                width=Inches(width), 
                height=Inches(height)
            ).table
            
            # Set headers
            table.cell(0, 0).text = "Metric"
            table.cell(0, 1).text = "Value"
            
            # Style headers
            for cell in [table.cell(0, 0), table.cell(0, 1)]:
                cell.text_frame.paragraphs[0].font.bold = True
                cell.text_frame.paragraphs[0].font.color.rgb = self.colors["primary"]
            
            # Add data
            for i, (key, value) in enumerate(data.items(), 1):
                table.cell(i, 0).text = str(key)
                table.cell(i, 1).text = str(value)
            
            return table
            
        except Exception as e:
            logger.warning(f"Failed to create table: {e}")
            return None
    
    def add_mathematical_notation(self, slide, formula: str, left: float = 1, top: float = 2, 
                                 width: float = 8, height: float = 1):
        """Add mathematical notation to a slide"""
        
        try:
            # Create text box for formula
            textbox = slide.shapes.add_textbox(
                left=Inches(left), 
                top=Inches(top), 
                width=Inches(width), 
                height=Inches(height)
            )
            
            text_frame = textbox.text_frame
            p = text_frame.paragraphs[0]
            p.text = formula
            p.font.size = Inches(0.8)
            p.font.color.rgb = self.colors["accent"]
            p.alignment = PP_ALIGN.CENTER
            
            return textbox
            
        except Exception as e:
            logger.warning(f"Failed to add mathematical notation: {e}")
            return None
    
    def create_workflow_diagram(self, slide, workflow_steps: List[str], left: float = 1, top: float = 2, 
                               width: float = 8, height: float = 4):
        """Create a workflow diagram on a slide"""
        
        try:
            # Create simple workflow using shapes and connectors
            step_width = width / len(workflow_steps)
            
            for i, step in enumerate(workflow_steps):
                # Create step box
                step_left = left + (i * step_width) + (step_width * 0.1)
                step_top = top + 1
                step_width_actual = step_width * 0.8
                step_height = 0.5
                
                # Add rectangle for step
                shape = slide.shapes.add_shape(
                    MSO_SHAPE.RECTANGLE,
                    left=Inches(step_left),
                    top=Inches(step_top),
                    width=Inches(step_width_actual),
                    height=Inches(step_height)
                )
                
                # Add text to step
                textbox = slide.shapes.add_textbox(
                    left=Inches(step_left),
                    top=Inches(step_top),
                    width=Inches(step_width_actual),
                    height=Inches(step_height)
                )
                
                text_frame = textbox.text_frame
                p = text_frame.paragraphs[0]
                p.text = step
                p.font.size = Inches(0.4)
                p.font.color.rgb = self.colors["text"]
                p.alignment = PP_ALIGN.CENTER
                
                # Add arrow connector if not last step
                if i < len(workflow_steps) - 1:
                    connector = slide.shapes.add_connector(
                        1,  # Arrow connector
                        left=Inches(step_left + step_width_actual),
                        top=Inches(step_top + step_height/2),
                        width=Inches(step_width * 0.2),
                        height=Inches(0.1)
                    )
            
            return True
            
        except Exception as e:
            logger.warning(f"Failed to create workflow diagram: {e}")
            return False
    
    def export_to_pdf(self, pptx_path: str) -> str:
        """Export PPTX to PDF (requires additional dependencies)"""
        
        try:
            # This would require additional libraries like python-pptx-to-pdf
            # For now, just return the PPTX path
            logger.info("PDF export not implemented, returning PPTX path")
            return pptx_path
            
        except Exception as e:
            logger.error(f"PDF export failed: {e}")
            return pptx_path
    
    def get_report_summary(self, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """Get a summary of the generated report"""
        
        execution_summary = analysis_results.get('execution_summary', {})
        
        return {
            "report_type": "PowerPoint Presentation",
            "total_slides": len(self.presentation.slides) if self.presentation else 0,
            "sections": [
                "Title & Executive Summary",
                "Methodology",
                "Data Overview",
                "Exploratory Data Analysis",
                "Hypothesis Testing Results",
                "Statistical Modeling Results",
                "Mathematical Formulas",
                "Conclusions",
                "Recommendations"
            ],
            "analysis_summary": {
                "total_tasks": execution_summary.get('total_tasks', 0),
                "completed_tasks": execution_summary.get('completed_tasks', 0),
                "failed_tasks": execution_summary.get('failed_tasks', 0),
                "execution_time": execution_summary.get('execution_time', 0)
            },
            "generated_at": pd.Timestamp.now().isoformat()
        }
