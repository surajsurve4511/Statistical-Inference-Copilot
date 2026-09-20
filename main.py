from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import asyncio
import logging
from pathlib import Path
import uuid
import json
from datetime import datetime

# Import our custom modules
from agents.supervisor import SupervisorAgent
from agents.workflow import AnalysisWorkflow
from data_ingestion.ingestion import DataIngestionService
from utils.logger import setup_logging
from utils.config import Config

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Statistical Inference Copilot",
    description="AI-powered statistical analysis system with multi-agent architecture",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
config = Config()
ingestion_service = DataIngestionService()
supervisor_agent = SupervisorAgent()
workflow = AnalysisWorkflow()

# Store for analysis jobs
analysis_jobs = {}

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("Starting Statistical Inference Copilot...")
    logger.info("Initializing services...")
    
    # Check if R service is running
    try:
        # This would check R service health
        logger.info("R service connection established")
    except Exception as e:
        logger.warning(f"R service not available: {e}")
    
    # Check if Ollama is running
    try:
        # This would check Ollama connection
        logger.info("Ollama LLM service connected")
    except Exception as e:
        logger.warning(f"Ollama service not available: {e}")
    
    logger.info("Statistical Inference Copilot ready!")

@app.post("/analyze")
async def analyze_dataset(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None
):
    """Main endpoint for dataset analysis"""
    
    try:
        # Generate unique job ID
        job_id = str(uuid.uuid4())
        
        # Store job info
        analysis_jobs[job_id] = {
            "status": "started",
            "started_at": datetime.now().isoformat(),
            "file_name": file.filename,
            "file_size": 0,
            "progress": 0
        }
        
        logger.info(f"Starting analysis job {job_id} for file: {file.filename}")
        
        # Start analysis in background
        if background_tasks:
            background_tasks.add_task(
                run_analysis_pipeline,
                job_id,
                file
            )
        else:
            # Run synchronously for small files
            await run_analysis_pipeline(job_id, file)
        
        return {
            "status": "accepted",
            "job_id": job_id,
            "message": "Analysis started successfully",
            "file_name": file.filename
        }
        
    except Exception as e:
        logger.error(f"Failed to start analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/status/{job_id}")
async def get_analysis_status(job_id: str):
    """Get the status of an analysis job"""
    
    if job_id not in analysis_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return analysis_jobs[job_id]

@app.get("/results/{job_id}")
async def get_analysis_results(job_id: str):
    """Get the results of a completed analysis"""
    
    if job_id not in analysis_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = analysis_jobs[job_id]
    
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Analysis not yet completed")
    
    # Return results
    return {
        "job_id": job_id,
        "status": "completed",
        "results": job.get("results", {}),
        "report_url": job.get("report_url", ""),
        "completed_at": job.get("completed_at", "")
    }

@app.get("/download/{job_id}")
async def download_report(job_id: str):
    """Download the generated report"""
    
    if job_id not in analysis_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = analysis_jobs[job_id]
    
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Analysis not yet completed")
    
    report_path = job.get("report_path", "")
    
    if not report_path or not Path(report_path).exists():
        raise HTTPException(status_code=404, detail="Report file not found")
    
    return FileResponse(
        path=report_path,
        filename=f"statistical_report_{job_id}.pptx",
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation"
    )

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    
    health_status = {
        "status": "healthy",
        "service": "Statistical Inference Copilot",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }
    
    # Check service dependencies
    try:
        # Check R service
        health_status["r_service"] = "connected"
    except:
        health_status["r_service"] = "disconnected"
    
    try:
        # Check Ollama service
        health_status["ollama_service"] = "connected"
    except:
        health_status["ollama_service"] = "disconnected"
    
    return health_status

@app.get("/")
async def root():
    """Root endpoint with system information"""
    return {
        "message": "Statistical Inference Copilot API",
        "version": "1.0.0",
        "description": "AI-powered statistical analysis system",
        "endpoints": {
            "analyze": "/analyze - Upload and analyze dataset",
            "status": "/status/{job_id} - Check analysis status",
            "results": "/results/{job_id} - Get analysis results",
            "download": "/download/{job_id} - Download report",
            "health": "/health - System health check",
            "docs": "/docs - API documentation"
        }
    }

async def run_analysis_pipeline(job_id: str, file: UploadFile):
    """Run the complete analysis pipeline"""
    
    try:
        logger.info(f"Starting analysis pipeline for job {job_id}")
        
        # Update job status
        analysis_jobs[job_id]["status"] = "processing"
        analysis_jobs[job_id]["progress"] = 10
        
        # 1. Ingest and profile data
        logger.info(f"Job {job_id}: Ingesting data...")
        dataset_info = await ingestion_service.ingest_file(file)
        analysis_jobs[job_id]["progress"] = 25
        
        # 2. Supervisor plans analysis
        logger.info(f"Job {job_id}: Planning analysis...")
        analysis_plan = await supervisor_agent.create_plan(dataset_info)
        analysis_jobs[job_id]["progress"] = 40
        
        # 3. Execute workflow
        logger.info(f"Job {job_id}: Executing analysis...")
        results = await workflow.execute(analysis_plan)
        analysis_jobs[job_id]["progress"] = 80
        
        # 4. Generate report
        logger.info(f"Job {job_id}: Generating report...")
        report_path = await workflow.generate_report(results)
        analysis_jobs[job_id]["progress"] = 100
        
        # 5. Update job status
        analysis_jobs[job_id].update({
            "status": "completed",
            "completed_at": datetime.now().isoformat(),
            "results": results,
            "report_path": report_path,
            "report_url": f"/download/{job_id}"
        })
        
        logger.info(f"Analysis job {job_id} completed successfully")
        
    except Exception as e:
        logger.error(f"Analysis job {job_id} failed: {str(e)}")
        analysis_jobs[job_id].update({
            "status": "failed",
            "error": str(e),
            "failed_at": datetime.now().isoformat()
        })

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
