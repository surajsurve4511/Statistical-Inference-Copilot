# Use R 4.3 base image
FROM rocker/r-base:4.3

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    libcurl4-openssl-dev \
    libssl-dev \
    libxml2-dev \
    libgdal-dev \
    libproj-dev \
    libgeos-dev \
    libudunits2-dev \
    libcairo2-dev \
    libtiff5-dev \
    libjpeg-dev \
    libpng-dev \
    libhdf5-dev \
    libnetcdf-dev \
    libgsl-dev \
    libfftw3-dev \
    libgmp-dev \
    libmpfr-dev \
    liblapack-dev \
    libopenblas-dev \
    && rm -rf /var/lib/apt/lists/*

# Set work directory
WORKDIR /app

# Copy R script files
COPY . .

# Install R packages
RUN Rscript -e "install.packages(c('plumber', 'ggplot2', 'dplyr', 'car', 'nortest', 'corrplot', 'moments', 'broom', 'readxl', 'writexl', 'jsonlite', 'httr', 'magrittr', 'stringr', 'tidyr', 'purrr', 'forcats', 'scales', 'gridExtra', 'RColorBrewer', 'viridis', 'ggrepel', 'ggthemes', 'plotly', 'DT', 'shiny', 'rmarkdown', 'knitr', 'pandoc', 'tinytex'), repos='https://cran.rstudio.com/')"

# Create non-root user
RUN useradd --create-home --shell /bin/bash ruser && \
    chown -R ruser:ruser /app
USER ruser

# Expose port
EXPOSE 8001

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8001/health || exit 1

# Run the R Plumber service
CMD ["Rscript", "start_plumber.R"]
