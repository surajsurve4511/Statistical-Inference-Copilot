# Statistical Inference Copilot 🤖📊

An AI-powered statistical analysis system that automatically runs hypothesis tests, builds models, and generates comprehensive reports on any uploaded dataset. Built with a multi-agent architecture using R as the math engine and Ollama LLM for intelligent reasoning.

## ✨ NEW: Advanced Statistical Analysis with Natural Language Generation

This system now includes **comprehensive statistical computation** and **intelligent insight generation** that produces human-readable narratives. See [ENHANCEMENT_SUMMARY.md](ENHANCEMENT_SUMMARY.md) for details.

### Enhanced Capabilities
- 🔬 **40+ statistical measures** per variable (mean, median, IQR, skewness, kurtosis, CV, etc.)
- 📊 **5 normality tests** with automatic consensus
- 📈 **Distribution fitting** across 10+ distributions with automatic selection
- 🎯 **3 outlier detection methods** with consensus reporting
- 🧮 **Automatic statistical test selection** based on assumption checking
- 📏 **Effect size calculations** (Cohen's d, Hedges' g, Cramér's V)
- 💬 **Natural language narratives** that explain statistical results in plain English
- 🧠 **Intelligent insight generation** that automatically identifies patterns, anomalies, and issues
- ⚡ **Prioritized recommendations** by severity and confidence
- 📝 **Publication-ready explanations** for all analyses

Quick start: `python demo_advanced_stats.py` | Documentation: [ADVANCED_FEATURES.md](ADVANCED_FEATURES.md) | Quick Guide: [QUICKSTART_ADVANCED.md](QUICKSTART_ADVANCED.md)

## 🚀 Features

- **Multi-Agent Architecture**: Specialized agents for EDA, hypothesis testing, modeling, and reporting
- **Intelligent Analysis Planning**: LLM-powered supervisor that creates optimal analysis workflows
- **Comprehensive Statistical Testing**: t-tests, ANOVA, correlation analysis, chi-square tests, and more
- **Advanced Modeling**: Linear/logistic regression with diagnostics and validation
- **Automated Report Generation**: Professional PPTX reports with mathematical formulas and insights
- **Multi-Format Support**: CSV, Excel, JSON, PDF, images, and more
- **R Integration**: Robust statistical computations via R Plumber API
- **Real-time Progress Tracking**: Monitor analysis progress and download results

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   FastAPI       │    │   R Plumber     │    │   Ollama LLM    │
│   Orchestrator  │◄──►│   Service       │◄──►│   Supervisor    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Data          │    │   Statistical   │    │   Report        │
│   Ingestion     │    │   Computation   │    │   Generator     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   EDA Agent     │    │   Hypothesis    │    │   Modeling      │
│   (Exploratory) │    │   Agent         │    │   Agent         │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 🛠️ Installation

### Prerequisites

- Python 3.8+
- R 4.0+
- Ollama (for LLM capabilities)

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/statistical-inference-copilot.git
cd statistical-inference-copilot
```

### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 3. Install R Dependencies

```r
# Install required R packages
install.packages(c(
  "plumber", "ggplot2", "dplyr", "car", "nortest", 
  "corrplot", "moments", "broom"
))
```

### 4. Install Ollama

```bash
# macOS/Linux
curl -fsSL https://ollama.ai/install.sh | sh

# Windows
# Download from https://ollama.ai/download
```

### 5. Pull LLM Model

```bash
ollama pull llama3.1:8b-instruct
```

## 🚀 Quick Start

### 1. Start R Service

```bash
cd r_service
Rscript start_plumber.R
```

The R service will start on `http://localhost:8001`

### 2. Start Ollama Service

```bash
ollama serve
```

### 3. Start the Main Application

```bash
python main.py
```

The API will be available at `http://localhost:8000`

### 4. Access the API

- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## 📊 Usage

### Upload and Analyze Dataset

```bash
curl -X POST "http://localhost:8000/analyze" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@your_dataset.csv"
```

### Check Analysis Status

```bash
curl "http://localhost:8000/status/{job_id}"
```

### Download Report

```bash
curl "http://localhost:8000/download/{job_id}" \
  --output "statistical_report.pptx"
```

### Python Client Example

```python
import requests

# Upload dataset
with open('dataset.csv', 'rb') as f:
    response = requests.post(
        'http://localhost:8000/analyze',
        files={'file': f}
    )
    job_id = response.json()['job_id']

# Check status
status = requests.get(f'http://localhost:8000/status/{job_id}').json()

# Download report when complete
if status['status'] == 'completed':
    report = requests.get(f'http://localhost:8000/download/{job_id}')
    with open('report.pptx', 'wb') as f:
        f.write(report.content)
```

## 🔧 Configuration

Create a `.env` file to customize settings:

```env
# Server settings
HOST=0.0.0.0
PORT=8000

# R service settings
R_SERVICE_URL=http://localhost:8001
R_SERVICE_TIMEOUT=30

# Ollama settings
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b-instruct
OLLAMA_TIMEOUT=60

# Analysis settings
MAX_ANALYSIS_TIME=300
MAX_CONCURRENT_JOBS=5

# File settings
MAX_FILE_SIZE=104857600
ALLOWED_EXTENSIONS=.csv,.xlsx,.xls,.parquet,.json,.txt,.pdf,.png,.jpg,.zip
```

## 📈 Supported Analysis Types

### Exploratory Data Analysis (EDA)
- Data profiling and summary statistics
- Distribution analysis with normality tests
- Correlation analysis and heatmaps
- Missing data pattern analysis
- Outlier detection and visualization

### Hypothesis Testing
- **Two-group comparisons**: t-tests, Mann-Whitney U
- **Multiple-group comparisons**: ANOVA, Kruskal-Wallis
- **Correlation analysis**: Pearson, Spearman
- **Categorical association**: Chi-square, Fisher's exact
- **Assumption checking**: Normality, homogeneity of variance

### Statistical Modeling
- **Linear Regression**: With diagnostics (residuals, VIF, normality)
- **Logistic Regression**: Binary classification with validation
- **Model validation**: Cross-validation, performance metrics
- **Diagnostic plots**: Residual analysis, QQ plots

### Report Generation
- Executive summary with key findings
- Methodology and approach documentation
- Results with statistical significance
- Mathematical formulas and interpretations
- Conclusions and recommendations
- Professional PowerPoint presentation

## 🧠 Multi-Agent System

### Supervisor Agent
- **Role**: Orchestrates analysis workflow and makes intelligent decisions
- **Capabilities**: 
  - Analyzes dataset characteristics
  - Plans optimal analysis sequence
  - Selects appropriate statistical tests
  - Manages agent coordination
- **LLM Integration**: Uses Ollama for reasoning and planning

### EDA Agent
- **Role**: Performs exploratory data analysis
- **Capabilities**:
  - Data profiling and quality assessment
  - Distribution analysis and visualization
  - Correlation and pattern detection
  - Insight generation

### Hypothesis Agent
- **Role**: Executes statistical hypothesis tests
- **Capabilities**:
  - Automatic test selection based on data characteristics
  - Assumption checking and validation
  - Effect size calculation
  - Result interpretation

### Modeling Agent
- **Role**: Builds and validates statistical models
- **Capabilities**:
  - Model selection and fitting
  - Assumption validation
  - Performance metrics calculation
  - Diagnostic analysis

### Report Agent
- **Role**: Generates comprehensive reports
- **Capabilities**:
  - PowerPoint presentation creation
  - Mathematical formula rendering
  - Chart and visualization integration
  - Professional formatting

## 🔍 Supported File Formats

| Format | Description | OCR Support |
|--------|-------------|-------------|
| CSV | Comma-separated values | No |
| Excel | .xlsx, .xls files | No |
| JSON | JavaScript Object Notation | No |
| Parquet | Columnar storage format | No |
| PDF | Portable Document Format | Yes |
| Images | PNG, JPG, JPEG | Yes (OCR) |
| ZIP | Compressed archives | Yes |
| Text | Plain text files | No |

## 📊 Mathematical Formulas

The system includes comprehensive mathematical notation for:

- **t-test**: `t = (x̄₁ - x̄₂) / √(s₁²/n₁ + s₂²/n₂)`
- **ANOVA**: `F = MS_between / MS_within`
- **Pearson Correlation**: `r = Σ((x-x̄)(y-ȳ)) / √(Σ(x-x̄)² Σ(y-ȳ)²)`
- **Chi-square**: `χ² = Σ((O-E)²/E)`
- **Linear Regression**: `y = β₀ + β₁x₁ + β₂x₂ + ... + ε`
- **Logistic Regression**: `logit(p) = β₀ + β₁x₁ + β₂x₂ + ...`

## 🚀 Performance & Scalability

- **Concurrent Analysis**: Supports multiple simultaneous jobs
- **Background Processing**: Long-running analyses don't block the API
- **Progress Tracking**: Real-time status updates for each analysis
- **Resource Management**: Configurable timeouts and memory limits
- **Error Handling**: Graceful fallbacks and comprehensive logging

## 🔒 Security & Privacy

- **File Validation**: Strict file type and size restrictions
- **Input Sanitization**: Protection against malicious uploads
- **Temporary Storage**: Files are processed in isolated environments
- **Access Control**: Configurable CORS and origin restrictions
- **Audit Logging**: Complete analysis history and logging

## 🧪 Testing

```bash
# Run unit tests
python -m pytest tests/

# Run integration tests
python -m pytest tests/integration/

# Run with coverage
python -m pytest --cov=. tests/
```

## 📚 API Documentation

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/analyze` | Upload and analyze dataset |
| `GET` | `/status/{job_id}` | Check analysis status |
| `GET` | `/results/{job_id}` | Get analysis results |
| `GET` | `/download/{job_id}` | Download generated report |
| `GET` | `/health` | System health check |

### Request/Response Examples

See the interactive API documentation at `/docs` for complete examples.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **R Community**: For the comprehensive statistical computing ecosystem
- **Ollama Team**: For the efficient local LLM inference
- **FastAPI**: For the modern, fast web framework
- **Statistical Research**: For the methodological foundations

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/yourusername/statistical-inference-copilot/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/statistical-inference-copilot/discussions)
- **Documentation**: [Wiki](https://github.com/yourusername/statistical-inference-copilot/wiki)

## 🔮 Roadmap

- [ ] **Advanced Models**: Time series, survival analysis, mixed effects
- [ ] **Deep Learning**: Neural networks for complex patterns
- [ ] **Real-time Analysis**: Streaming data processing
- [ ] **Collaborative Features**: Multi-user analysis sharing
- [ ] **Mobile App**: iOS/Android companion applications
- [ ] **Cloud Deployment**: AWS, Azure, GCP deployment guides
- [ ] **Custom Models**: User-defined statistical procedures
- [ ] **API Integrations**: Connection to external data sources

---

**Built with ❤️ for the statistical analysis community**

*Transform your data into insights with AI-powered statistical reasoning*
