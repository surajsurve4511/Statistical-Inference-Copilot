#!/usr/bin/env Rscript

# Start R Plumber service for Statistical Inference Copilot
# This script starts the R Plumber API service

library(plumber)

# Set working directory to script location
script_dir <- dirname(sys.frame(1)$ofile)
if (is.null(script_dir)) {
  script_dir <- getwd()
}
setwd(script_dir)

# Load the plumber API
api <- plumb("plumber.R")

# Configure the API
api$setDocs(TRUE)  # Enable API documentation
api$setDebug(TRUE) # Enable debug mode for development

# Set port
port <- 8001

cat("Starting R Plumber service...\n")
cat("Service will be available at: http://localhost:", port, "\n", sep="")
cat("API documentation: http://localhost:", port, "/__docs__\n", sep="")
cat("Health check: http://localhost:", port, "/health\n", sep="")
cat("Press Ctrl+C to stop the service\n\n")

# Start the service
tryCatch({
  api$run(host = "0.0.0.0", port = port)
}, error = function(e) {
  cat("Error starting service:", e$message, "\n")
  cat("Make sure port", port, "is available and R packages are installed\n")
}, interrupt = function() {
  cat("\nService stopped by user\n")
}, finally = {
  cat("R Plumber service stopped\n")
})
