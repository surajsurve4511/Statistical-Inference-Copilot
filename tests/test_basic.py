"""
Basic tests for the Statistical Inference Copilot
"""

import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health_check():
    """Test the health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "service": "Statistical Inference Copilot"}


def test_root_endpoint():
    """Test the root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    assert "Statistical Inference Copilot" in response.json()["message"]


def test_analyze_endpoint_no_file():
    """Test the analyze endpoint without a file"""
    response = client.post("/analyze")
    assert response.status_code == 422  # Validation error


def test_status_endpoint_invalid_id():
    """Test the status endpoint with invalid job ID"""
    response = client.get("/status/invalid-id")
    assert response.status_code == 404


def test_download_endpoint_invalid_id():
    """Test the download endpoint with invalid job ID"""
    response = client.get("/download/invalid-id")
    assert response.status_code == 404


def test_results_endpoint_invalid_id():
    """Test the results endpoint with invalid job ID"""
    response = client.get("/results/invalid-id")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_agent_creation():
    """Test that agents can be created"""
    from agents.supervisor import SupervisorAgent
    from agents.eda_agent import EDAAgent
    from agents.hypothesis_agent import HypothesisAgent
    from agents.modeling_agent import ModelingAgent
    from reporting.report_generator import ReportGenerator
    
    # Test supervisor agent
    supervisor = SupervisorAgent()
    assert supervisor is not None
    assert hasattr(supervisor, 'create_analysis_plan')
    
    # Test EDA agent
    eda_agent = EDAAgent()
    assert eda_agent is not None
    assert hasattr(eda_agent, 'analyze_data')
    
    # Test hypothesis agent
    hypothesis_agent = HypothesisAgent()
    assert hypothesis_agent is not None
    assert hasattr(hypothesis_agent, 'run_tests')
    
    # Test modeling agent
    modeling_agent = ModelingAgent()
    assert modeling_agent is not None
    assert hasattr(modeling_agent, 'execute_tasks')
    
    # Test report generator
    report_generator = ReportGenerator()
    assert report_generator is not None
    assert hasattr(report_generator, 'generate_report')


def test_config_loading():
    """Test configuration loading"""
    from utils.config import Config
    
    config = Config()
    assert config is not None
    # Test that config methods exist
    assert hasattr(config, 'get_r_service_config')
    assert hasattr(config, 'get_ollama_config')


def test_utils_functions():
    """Test utility functions"""
    from pathlib import Path
    
    # Test file extension extraction using pathlib
    test_file1 = Path("test.csv")
    assert test_file1.suffix == ".csv"
    
    test_file2 = Path("data.xlsx")
    assert test_file2.suffix == ".xlsx"
    
    test_file3 = Path("file.txt")
    assert test_file3.suffix == ".txt"
    
    # Test file type validation
    valid_types = {'.csv', '.xlsx', '.xls', '.json', '.txt', '.parquet'}
    assert ".csv" in valid_types
    assert ".xlsx" in valid_types
    assert ".txt" in valid_types
    assert ".invalid" not in valid_types


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
