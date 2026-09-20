import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, Union
import json
import logging
from pathlib import Path
import io
import tempfile
import shutil
from fastapi import UploadFile
import openpyxl
from PIL import Image
import pytesseract
import fitz  # PyMuPDF
import zipfile
import csv

from utils.logger import get_logger

logger = get_logger(__name__)

class DataIngestionService:
    """Service for ingesting and profiling various data formats"""
    
    def __init__(self):
        self.supported_formats = {
            '.csv': self._read_csv,
            '.xlsx': self._read_excel,
            '.xls': self._read_excel,
            '.parquet': self._read_parquet,
            '.json': self._read_json,
            '.txt': self._read_text,
            '.pdf': self._read_pdf,
            '.png': self._read_image,
            '.jpg': self._read_image,
            '.jpeg': self._read_image,
            '.zip': self._read_zip
        }
    
    async def ingest_file(self, file: UploadFile) -> Dict[str, Any]:
        """Main method to ingest and profile a file"""
        
        try:
            logger.info(f"Starting ingestion of file: {file.filename}")
            
            # Determine file format
            file_extension = Path(file.filename).suffix.lower()
            
            if file_extension not in self.supported_formats:
                raise ValueError(f"Unsupported file format: {file_extension}")
            
            # Read the file
            data = await self._read_file(file, file_extension)
            
            # Profile the data
            profile = await self._profile_data(data)
            
            # Add metadata
            profile['metadata'] = {
                'filename': file.filename,
                'file_size': file.size,
                'file_type': file_extension,
                'ingestion_timestamp': pd.Timestamp.now().isoformat(),
                'ingestion_method': self.supported_formats[file_extension].__name__
            }
            
            logger.info(f"Successfully ingested file: {file.filename}")
            return profile
            
        except Exception as e:
            logger.error(f"Failed to ingest file {file.filename}: {str(e)}")
            raise
    
    async def _read_file(self, file: UploadFile, extension: str) -> Union[pd.DataFrame, Dict[str, Any]]:
        """Read file based on its extension"""
        
        # Save file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=extension) as temp_file:
            shutil.copyfileobj(file.file, temp_file)
            temp_path = temp_file.name
        
        try:
            # Read file using appropriate method
            read_method = self.supported_formats[extension]
            data = read_method(temp_path)
            
            return data
            
        finally:
            # Clean up temporary file
            Path(temp_path).unlink(missing_ok=True)
    
    def _read_csv(self, file_path: str) -> pd.DataFrame:
        """Read CSV file"""
        try:
            # Try to detect encoding and delimiter
            with open(file_path, 'r', encoding='utf-8') as f:
                sample = f.read(1024)
            
            # Detect delimiter
            sniffer = csv.Sniffer()
            delimiter = sniffer.sniff(sample).delimiter
            
            # Read with detected parameters
            df = pd.read_csv(file_path, delimiter=delimiter, encoding='utf-8')
            
        except UnicodeDecodeError:
            # Try with different encoding
            df = pd.read_csv(file_path, delimiter=delimiter, encoding='latin-1')
        
        return df
    
    def _read_excel(self, file_path: str) -> pd.DataFrame:
        """Read Excel file"""
        try:
            # Read all sheets
            excel_file = openpyxl.load_workbook(file_path, read_only=True)
            sheet_names = excel_file.sheetnames
            
            if len(sheet_names) == 1:
                # Single sheet
                df = pd.read_excel(file_path, sheet_name=sheet_names[0])
            else:
                # Multiple sheets - read first sheet by default
                df = pd.read_excel(file_path, sheet_name=sheet_names[0])
                df.attrs['all_sheets'] = sheet_names
            
            return df
            
        except Exception as e:
            logger.error(f"Error reading Excel file: {e}")
            raise
    
    def _read_parquet(self, file_path: str) -> pd.DataFrame:
        """Read Parquet file"""
        return pd.read_parquet(file_path)
    
    def _read_json(self, file_path: str) -> Union[pd.DataFrame, Dict[str, Any]]:
        """Read JSON file"""
        with open(file_path, 'r') as f:
            data = json.load(f)
        
        # If it's a list of dictionaries, convert to DataFrame
        if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
            return pd.DataFrame(data)
        elif isinstance(data, dict):
            # If it's a nested structure, try to extract tabular data
            return self._extract_tabular_from_json(data)
        else:
            return data
    
    def _read_text(self, file_path: str) -> pd.DataFrame:
        """Read text file and attempt to parse as structured data"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Try to parse as CSV first
        try:
            from io import StringIO
            df = pd.read_csv(StringIO(content))
            return df
        except:
            pass
        
        # Try to parse as JSON
        try:
            data = json.loads(content)
            if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
                return pd.DataFrame(data)
        except:
            pass
        
        # If all else fails, return as single column
        lines = content.strip().split('\n')
        return pd.DataFrame({'content': lines})
    
    def _read_pdf(self, file_path: str) -> Dict[str, Any]:
        """Read PDF file and extract text/tables"""
        try:
            doc = fitz.open(file_path)
            extracted_data = {
                'text': [],
                'tables': [],
                'images': [],
                'metadata': doc.metadata
            }
            
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                
                # Extract text
                text = page.get_text()
                if text.strip():
                    extracted_data['text'].append({
                        'page': page_num + 1,
                        'content': text.strip()
                    })
                
                # Extract tables
                tables = page.get_tables()
                for table in tables:
                    if table:
                        df_table = pd.DataFrame(table[1:], columns=table[0])
                        extracted_data['tables'].append({
                            'page': page_num + 1,
                            'data': df_table
                        })
                
                # Extract images
                images = page.get_images()
                extracted_data['images'].extend(images)
            
            doc.close()
            
            # If we found tables, return the first one as primary data
            if extracted_data['tables']:
                return {
                    'primary_data': extracted_data['tables'][0]['data'],
                    'extracted_content': extracted_data
                }
            else:
                # Return text content as structured data
                text_df = pd.DataFrame(extracted_data['text'])
                return {
                    'primary_data': text_df,
                    'extracted_content': extracted_data
                }
                
        except Exception as e:
            logger.error(f"Error reading PDF file: {e}")
            raise
    
    def _read_image(self, file_path: str) -> Dict[str, Any]:
        """Read image file and extract text using OCR"""
        try:
            image = Image.open(file_path)
            
            # Extract text using OCR
            text = pytesseract.image_to_string(image)
            
            # Extract data using OCR
            data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DATAFRAME)
            
            # Clean up OCR data
            data = data[data['conf'] > 0]  # Remove low confidence results
            
            extracted_data = {
                'text': text,
                'ocr_data': data,
                'image_info': {
                    'size': image.size,
                    'mode': image.mode,
                    'format': image.format
                }
            }
            
            # If we found structured data, return it
            if not data.empty and len(data) > 1:
                return {
                    'primary_data': data,
                    'extracted_content': extracted_data
                }
            else:
                # Return text as structured data
                text_df = pd.DataFrame({'text': [text]})
                return {
                    'primary_data': text_df,
                    'extracted_content': extracted_data
                }
                
        except Exception as e:
            logger.error(f"Error reading image file: {e}")
            raise
    
    def _read_zip(self, file_path: str) -> Dict[str, Any]:
        """Read ZIP file and extract contents"""
        try:
            with zipfile.ZipFile(file_path, 'r') as zip_ref:
                file_list = zip_ref.namelist()
                
                extracted_data = {}
                
                for file_name in file_list:
                    if file_name.endswith(('.csv', '.xlsx', '.xls', '.json', '.txt')):
                        # Extract and read supported file
                        with zip_ref.open(file_name) as file:
                            content = file.read()
                            
                            # Determine file type
                            ext = Path(file_name).suffix.lower()
                            
                            if ext == '.csv':
                                # Try to decode and parse CSV
                                try:
                                    text_content = content.decode('utf-8')
                                    df = pd.read_csv(io.StringIO(text_content))
                                    extracted_data[file_name] = df
                                except:
                                    extracted_data[file_name] = content
                            
                            elif ext in ['.xlsx', '.xls']:
                                # Save temporarily and read
                                with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as temp_file:
                                    temp_file.write(content)
                                    temp_path = temp_file.name
                                
                                try:
                                    df = pd.read_excel(temp_path)
                                    extracted_data[file_name] = df
                                finally:
                                    Path(temp_path).unlink(missing_ok=True)
                            
                            else:
                                extracted_data[file_name] = content
                
                # Return the first DataFrame found as primary data
                primary_data = None
                for file_name, data in extracted_data.items():
                    if isinstance(data, pd.DataFrame):
                        primary_data = data
                        break
                
                if primary_data is None:
                    # Create a summary DataFrame
                    summary_data = []
                    for file_name, data in extracted_data.items():
                        if isinstance(data, pd.DataFrame):
                            summary_data.append({
                                'file_name': file_name,
                                'rows': len(data),
                                'columns': len(data.columns),
                                'data_type': 'DataFrame'
                            })
                        else:
                            summary_data.append({
                                'file_name': file_name,
                                'size': len(data) if hasattr(data, '__len__') else 'Unknown',
                                'data_type': type(data).__name__
                            })
                    
                    primary_data = pd.DataFrame(summary_data)
                
                return {
                    'primary_data': primary_data,
                    'extracted_content': extracted_data,
                    'file_list': file_list
                }
                
        except Exception as e:
            logger.error(f"Error reading ZIP file: {e}")
            raise
    
    def _extract_tabular_from_json(self, data: Dict[str, Any]) -> pd.DataFrame:
        """Extract tabular data from nested JSON structure"""
        
        def flatten_dict(d, parent_key='', sep='_'):
            """Flatten nested dictionary"""
            items = []
            for k, v in d.items():
                new_key = f"{parent_key}{sep}{k}" if parent_key else k
                if isinstance(v, dict):
                    items.extend(flatten_dict(v, new_key, sep=sep).items())
                elif isinstance(v, list):
                    # Handle lists
                    if v and isinstance(v[0], dict):
                        # List of dictionaries - convert to DataFrame
                        return pd.DataFrame(v)
                    else:
                        items.append((new_key, v))
                else:
                    items.append((new_key, v))
            return dict(items)
        
        # Try to find tabular data
        if isinstance(data, dict):
            # Look for common patterns
            for key in ['data', 'results', 'items', 'records', 'rows']:
                if key in data and isinstance(data[key], list):
                    if data[key] and isinstance(data[key][0], dict):
                        return pd.DataFrame(data[key])
            
            # Try flattening
            flattened = flatten_dict(data)
            if flattened:
                return pd.DataFrame([flattened])
        
        # If no tabular data found, return as single row
        return pd.DataFrame([data])
    
    async def _profile_data(self, data: Union[pd.DataFrame, Dict[str, Any]]) -> Dict[str, Any]:
        """Profile the ingested data"""
        
        if isinstance(data, dict) and 'primary_data' in data:
            # Handle extracted content
            primary_data = data['primary_data']
            extracted_content = data.get('extracted_content', {})
        else:
            primary_data = data
            extracted_content = {}
        
        if isinstance(primary_data, pd.DataFrame):
            profile = self._profile_dataframe(primary_data)
        else:
            profile = self._profile_other_data(primary_data)
        
        # Add extracted content info
        if extracted_content:
            profile['extracted_content'] = {
                'has_text': 'text' in extracted_content,
                'has_tables': 'tables' in extracted_content and extracted_content['tables'],
                'has_images': 'images' in extracted_content and extracted_content['images'],
                'content_summary': self._summarize_extracted_content(extracted_content)
            }
        
        return profile
    
    def _profile_dataframe(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Profile a pandas DataFrame"""
        
        profile = {
            'data_type': 'DataFrame',
            'shape': df.shape,
            'memory_usage': df.memory_usage(deep=True).sum(),
            'columns': {},
            'summary_stats': {},
            'missing_data': {},
            'data_quality': {}
        }
        
        # Profile each column
        for col in df.columns:
            col_data = df[col]
            
            # Basic info
            profile['columns'][col] = {
                'dtype': str(col_data.dtype),
                'unique_count': col_data.nunique(),
                'missing_count': col_data.isnull().sum(),
                'missing_percentage': (col_data.isnull().sum() / len(df)) * 100
            }
            
            # Data type classification
            if pd.api.types.is_numeric_dtype(col_data):
                profile['columns'][col]['data_type'] = 'numeric'
                profile['columns'][col]['min'] = float(col_data.min()) if not col_data.empty else None
                profile['columns'][col]['max'] = float(col_data.max()) if not col_data.empty else None
                profile['columns'][col]['mean'] = float(col_data.mean()) if not col_data.empty else None
                profile['columns'][col]['std'] = float(col_data.std()) if not col_data.empty else None
                
            elif pd.api.types.is_datetime64_dtype(col_data):
                profile['columns'][col]['data_type'] = 'datetime'
                profile['columns'][col]['min_date'] = col_data.min().isoformat() if not col_data.empty else None
                profile['columns'][col]['max_date'] = col_data.max().isoformat() if not col_data.empty else None
                
            elif pd.api.types.is_categorical_dtype(col_data) or col_data.dtype == 'object':
                profile['columns'][col]['data_type'] = 'categorical'
                profile['columns'][col]['top_values'] = col_data.value_counts().head(5).to_dict()
                
            else:
                profile['columns'][col]['data_type'] = 'other'
        
        # Overall data quality metrics
        profile['data_quality'] = {
            'total_missing': df.isnull().sum().sum(),
            'missing_percentage': (df.isnull().sum().sum() / (df.shape[0] * df.shape[1])) * 100,
            'duplicate_rows': df.duplicated().sum(),
            'duplicate_percentage': (df.duplicated().sum() / len(df)) * 100
        }
        
        # Suggest analysis approaches
        profile['analysis_suggestions'] = self._suggest_analysis_approaches(df)
        
        return profile
    
    def _profile_other_data(self, data: Any) -> Dict[str, Any]:
        """Profile non-DataFrame data"""
        
        profile = {
            'data_type': type(data).__name__,
            'size': len(data) if hasattr(data, '__len__') else 'Unknown',
            'structure': str(type(data))
        }
        
        if isinstance(data, (list, tuple)):
            profile['length'] = len(data)
            if data:
                profile['first_item_type'] = type(data[0]).__name__
                profile['sample_items'] = data[:5]
        
        elif isinstance(data, dict):
            profile['keys'] = list(data.keys())
            profile['nested_structure'] = {k: type(v).__name__ for k, v in data.items()}
        
        return profile
    
    def _summarize_extracted_content(self, extracted_content: Dict[str, Any]) -> Dict[str, Any]:
        """Summarize extracted content from complex files"""
        
        summary = {}
        
        if 'text' in extracted_content:
            text_content = extracted_content['text']
            if isinstance(text_content, list):
                summary['text_pages'] = len(text_content)
                summary['total_text_length'] = sum(len(item.get('content', '')) for item in text_content)
            else:
                summary['text_length'] = len(text_content)
        
        if 'tables' in extracted_content:
            tables = extracted_content['tables']
            summary['table_count'] = len(tables)
            if tables:
                summary['table_shapes'] = [table['data'].shape for table in tables]
        
        if 'images' in extracted_content:
            summary['image_count'] = len(extracted_content['images'])
        
        return summary
    
    def _suggest_analysis_approaches(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Suggest appropriate analysis approaches based on data characteristics"""
        
        suggestions = {
            'descriptive_analysis': [],
            'hypothesis_tests': [],
            'modeling_approaches': [],
            'visualization_types': []
        }
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
        datetime_cols = df.select_dtypes(include=['datetime64']).columns.tolist()
        
        # Descriptive analysis
        if numeric_cols:
            suggestions['descriptive_analysis'].extend([
                'summary_statistics',
                'distribution_analysis',
                'outlier_detection'
            ])
        
        if categorical_cols:
            suggestions['descriptive_analysis'].extend([
                'frequency_analysis',
                'cross_tabulation'
            ])
        
        # Hypothesis tests
        if len(numeric_cols) >= 2:
            suggestions['hypothesis_tests'].extend([
                'correlation_analysis',
                'regression_analysis'
            ])
        
        if len(categorical_cols) >= 1 and len(numeric_cols) >= 1:
            suggestions['hypothesis_tests'].extend([
                'group_comparison_tests',
                'anova_analysis'
            ])
        
        if len(categorical_cols) >= 2:
            suggestions['hypothesis_tests'].append('chi_square_tests')
        
        # Modeling approaches
        if len(numeric_cols) >= 2:
            suggestions['modeling_approaches'].extend([
                'linear_regression',
                'correlation_analysis'
            ])
        
        if len(categorical_cols) >= 1 and len(numeric_cols) >= 1:
            suggestions['modeling_approaches'].append('logistic_regression')
        
        # Visualization
        if numeric_cols:
            suggestions['visualization_types'].extend([
                'histograms',
                'box_plots',
                'scatter_plots'
            ])
        
        if categorical_cols:
            suggestions['visualization_types'].extend([
                'bar_charts',
                'pie_charts'
            ])
        
        if datetime_cols:
            suggestions['visualization_types'].append('time_series_plots')
        
        return suggestions
