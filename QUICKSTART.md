# 🚀 Quick Start Guide

Get the Statistical Inference Copilot running in 5 minutes!

## 📋 Prerequisites

- **Python 3.8+** - [Download here](https://python.org)
- **R 4.0+** - [Download here](https://cran.r-project.org)
- **Ollama** - [Download here](https://ollama.ai)

## ⚡ Quick Setup

### 1. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 2. Install R Dependencies
```r
# In R console or RStudio
install.packages(c("plumber", "ggplot2", "dplyr", "car", "nortest", "corrplot", "moments", "broom"))
```

### 3. Install Ollama and Pull Model
```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Pull the LLM model
ollama pull llama3.1:8b-instruct
```

### 4. Start All Services

**Windows:**
```bash
start.bat
```

**macOS/Linux:**
```bash
chmod +x start.sh
./start.sh
```

**PowerShell:**
```powershell
.\start.ps1
```

## 🌐 Access Your System

- **API**: http://localhost:8000
- **Documentation**: http://localhost:8000/docs
- **R Service**: http://localhost:8001
- **Ollama**: http://localhost:11434

## 📊 Test with Sample Data

1. **Upload a CSV file** via the `/analyze` endpoint
2. **Check status** with `/status/{job_id}`
3. **Download report** with `/download/{job_id}`

## 🐳 Docker Alternative

If you prefer containers:

```bash
# Build and run
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## 🛠️ Development

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Run tests
make test

# Format code
make format

# Lint code
make lint
```

## 📚 Next Steps

- Read the [full README](README.md) for detailed documentation
- Check out the [API documentation](http://localhost:8000/docs)
- Explore the [example notebooks](examples/) for usage patterns
- Join our [community discussions](https://github.com/yourusername/statistical-inference-copilot/discussions)

## 🆘 Need Help?

- **Issues**: [GitHub Issues](https://github.com/yourusername/statistical-inference-copilot/issues)
- **Documentation**: [Wiki](https://github.com/yourusername/statistical-inference-copilot/wiki)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/statistical-inference-copilot/discussions)

---

**Happy analyzing! 🎉📊**
