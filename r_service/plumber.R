library(plumber)
library(ggplot2)
library(dplyr)
library(car)
library(nortest)
library(corrplot)
library(moments)
library(broom)

# Set seed for reproducibility
set.seed(123)

#* @get /health
#* @serializer json
function() {
  list(status = "healthy", service = "R Statistical Service", timestamp = Sys.time())
}

#* @post /describe
#* @serializer json
function(req) {
  tryCatch({
    # Parse request
    body <- req$body
    data <- as.data.frame(body$data)
    columns <- body$columns
    
    if (nrow(data) == 0) {
      return(list(error = "No data provided"))
    }
    
    # Basic summary statistics
    summary_stats <- list()
    
    for (col in columns) {
      if (is.numeric(data[[col]])) {
        col_data <- data[[col]]
        col_data <- col_data[!is.na(col_data)]
        
        if (length(col_data) > 0) {
          summary_stats[[col]] <- list(
            n = length(col_data),
            mean = mean(col_data),
            median = median(col_data),
            sd = sd(col_data),
            min = min(col_data),
            max = max(col_data),
            q25 = quantile(col_data, 0.25),
            q75 = quantile(col_data, 0.75),
            skewness = moments::skewness(col_data),
            kurtosis = moments::kurtosis(col_data)
          )
        }
      }
    }
    
    # Normality tests for numeric columns
    normality_tests <- list()
    for (col in columns) {
      if (is.numeric(data[[col]])) {
        col_data <- data[[col]]
        col_data <- col_data[!is.na(col_data)]
        
        if (length(col_data) > 3) {
          # Shapiro-Wilk test
          shapiro_result <- shapiro.test(col_data)
          
          # Anderson-Darling test
          ad_result <- ad.test(col_data)
          
          normality_tests[[col]] <- list(
            shapiro_wilk = list(
              statistic = shapiro_result$statistic,
              p_value = shapiro_result$p.value,
              is_normal = shapiro_result$p.value > 0.05
            ),
            anderson_darling = list(
              statistic = ad_result$statistic,
              p_value = ad_result$p.value,
              is_normal = ad_result$p.value > 0.05
            )
          )
        }
      }
    }
    
    list(
      summary_statistics = summary_stats,
      normality_tests = normality_tests,
      timestamp = Sys.time(),
      seed = 123
    )
    
  }, error = function(e) {
    list(error = paste("Error in describe:", e$message))
  })
}

#* @post /test
#* @serializer json
function(req) {
  tryCatch({
    body <- req$body
    test_type <- body$test_type
    data <- as.data.frame(body$data)
    variables <- body$variables
    
    result <- list()
    
    if (test_type == "t_test") {
      # Independent t-test
      group_var <- variables$group
      value_var <- variables$value
      
      # Split data by groups
      groups <- unique(data[[group_var]])
      if (length(groups) != 2) {
        return(list(error = "T-test requires exactly 2 groups"))
      }
      
      group1_data <- data[data[[group_var]] == groups[1], value_var]
      group2_data <- data[data[[group_var]] == groups[2], value_var]
      
      # Check normality
      norm1 <- shapiro.test(group1_data)
      norm2 <- shapiro.test(group2_data)
      
      # Check homogeneity of variance
      var_test <- var.test(group1_data, group2_data)
      
      # Perform appropriate t-test
      if (norm1$p.value > 0.05 && norm2$p.value > 0.05 && var_test$p.value > 0.05) {
        # Equal variance t-test
        test_result <- t.test(group1_data, group2_data, var.equal = TRUE)
        test_name <- "Equal variance t-test"
      } else if (norm1$p.value > 0.05 && norm2$p.value > 0.05) {
        # Welch's t-test
        test_result <- t.test(group1_data, group2_data, var.equal = FALSE)
        test_name <- "Welch's t-test"
      } else {
        # Non-parametric alternative
        test_result <- wilcox.test(group1_data, group2_data)
        test_name <- "Mann-Whitney U test"
      }
      
      # Calculate effect size (Cohen's d)
      pooled_sd <- sqrt(((length(group1_data) - 1) * var(group1_data) + 
                         (length(group2_data) - 1) * var(group2_data)) / 
                        (length(group1_data) + length(group2_data) - 2))
      cohens_d <- (mean(group1_data) - mean(group2_data)) / pooled_sd
      
      result <- list(
        test_name = test_name,
        statistic = test_result$statistic,
        p_value = test_result$p.value,
        df = ifelse("parameter" %in% names(test_result), test_result$parameter, NA),
        effect_size = cohens_d,
        interpretation = ifelse(test_result$p.value < 0.05, 
                              "Significant difference between groups", 
                              "No significant difference between groups"),
        assumptions = list(
          normality_group1 = norm1$p.value > 0.05,
          normality_group2 = norm2$p.value > 0.05,
          homogeneity_of_variance = var_test$p.value > 0.05
        ),
        group_means = list(
          group1 = mean(group1_data),
          group2 = mean(group2_data)
        ),
        group_sizes = list(
          group1 = length(group1_data),
          group2 = length(group2_data)
        )
      )
    } else if (test_type == "anova") {
      # One-way ANOVA
      group_var <- variables$group
      value_var <- variables$value
      
      # Check normality for each group
      groups <- unique(data[[group_var]])
      normality_results <- list()
      
      for (group in groups) {
        group_data <- data[data[[group_var]] == group, value_var]
        if (length(group_data) > 3) {
          normality_results[[group]] <- shapiro.test(group_data)$p.value > 0.05
        }
      }
      
      # Perform ANOVA
      formula_str <- paste(value_var, "~", group_var)
      formula_obj <- as.formula(formula_str)
      
      anova_result <- aov(formula_obj, data = data)
      anova_summary <- summary(anova_result)
      
      # Calculate effect size (eta-squared)
      ss_between <- anova_summary[[1]]$`Sum Sq`[1]
      ss_total <- sum(anova_summary[[1]]$`Sum Sq`)
      eta_squared <- ss_between / ss_total
      
      result <- list(
        test_name = "One-way ANOVA",
        statistic = anova_summary[[1]]$`F value`[1],
        p_value = anova_summary[[1]]$`Pr(>F)`[1],
        df_between = anova_summary[[1]]$Df[1],
        df_within = anova_summary[[1]]$Df[2],
        effect_size = eta_squared,
        interpretation = ifelse(anova_summary[[1]]$`Pr(>F)`[1] < 0.05,
                              "Significant difference between groups",
                              "No significant difference between groups"),
        assumptions = list(
          normality_by_group = normality_results
        ),
        group_means = tapply(data[[value_var]], data[[group_var]], mean)
      )
    } else if (test_type == "pearson_correlation") {
      # Pearson correlation
      var1 <- variables$variable1
      var2 <- variables$variable2
      
      # Remove missing values
      complete_data <- data[complete.cases(data[c(var1, var2)]), ]
      
      if (nrow(complete_data) < 3) {
        return(list(error = "Insufficient data for correlation analysis"))
      }
      
      # Check normality
      norm1 <- shapiro.test(complete_data[[var1]])
      norm2 <- shapiro.test(complete_data[[var2]])
      
      # Perform correlation test
      cor_test <- cor.test(complete_data[[var1]], complete_data[[var2]], 
                          method = "pearson")
      
      result <- list(
        test_name = "Pearson correlation",
        correlation_coefficient = cor_test$estimate,
        p_value = cor_test$p.value,
        df = cor_test$parameter,
        confidence_interval = cor_test$conf.int,
        interpretation = ifelse(cor_test$p.value < 0.05,
                              "Significant correlation",
                              "No significant correlation"),
        assumptions = list(
          normality_variable1 = norm1$p.value > 0.05,
          normality_variable2 = norm2$p.value > 0.05
        ),
        sample_size = nrow(complete_data)
      )
    } else if (test_type == "chi_square") {
      # Chi-square test of independence
      var1 <- variables$variable1
      var2 <- variables$variable2
      
      # Create contingency table
      contingency_table <- table(data[[var1]], data[[var2]])
      
      # Check expected frequencies
      expected_freq <- chisq.test(contingency_table)$expected
      min_expected <- min(expected_freq)
      
      if (min_expected < 5) {
        # Use Fisher's exact test for small expected frequencies
        fisher_result <- fisher.test(contingency_table)
        test_name <- "Fisher's exact test"
        statistic <- NA
        p_value <- fisher_result$p.value
        df <- NA
      } else {
        # Use chi-square test
        chi_result <- chisq.test(contingency_table)
        test_name <- "Chi-square test of independence"
        statistic <- chi_result$statistic
        p_value <- chi_result$p.value
        df <- chi_result$parameter
      }
      
      result <- list(
        test_name = test_name,
        statistic = statistic,
        p_value = p_value,
        df = df,
        contingency_table = as.matrix(contingency_table),
        expected_frequencies = as.matrix(expected_freq),
        interpretation = ifelse(p_value < 0.05,
                              "Significant association between variables",
                              "No significant association between variables"),
        assumptions = list(
          expected_frequencies_adequate = min_expected >= 5
        )
      )
    }
    
    result$timestamp <- Sys.time()
    result$seed <- 123
    
    result
    
  }, error = function(e) {
    list(error = paste("Error in test:", e$message))
  })
}

#* @post /regress
#* @serializer json
function(req) {
  tryCatch({
    body <- req$body
    model_type <- body$model_type
    data <- as.data.frame(body$data)
    target <- body$target
    features <- body$features
    
    if (model_type == "linear_regression") {
      # Build formula
      formula_str <- paste(target, "~", paste(features, collapse = " + "))
      formula_obj <- as.formula(formula_str)
      
      # Fit model
      model <- lm(formula_obj, data = data)
      
      # Model summary
      summary_model <- summary(model)
      
      # Diagnostics
      residuals <- residuals(model)
      fitted_values <- fitted(model)
      
      # Normality of residuals
      residual_normality <- shapiro.test(residuals)
      
      # Homoscedasticity (Breusch-Pagan test)
      bp_test <- ncvTest(model)
      
      # Multicollinearity (VIF)
      vif_values <- vif(model)
      
      # Predictions and confidence intervals
      new_data <- data.frame(matrix(ncol = length(features), nrow = 1))
      colnames(new_data) <- features
      for (col in features) {
        new_data[[col]] <- mean(data[[col]], na.rm = TRUE)
      }
      
      prediction <- predict(model, new_data, interval = "prediction")
      confidence <- predict(model, new_data, interval = "confidence")
      
      result <- list(
        model_type = "Linear Regression",
        formula = formula_str,
        coefficients = as.list(coef(model)),
        r_squared = summary_model$r.squared,
        adjusted_r_squared = summary_model$adj.r.squared,
        f_statistic = summary_model$fstatistic[1],
        p_value = pf(summary_model$fstatistic[1], 
                    summary_model$fstatistic[2], 
                    summary_model$fstatistic[3], 
                    lower.tail = FALSE),
        diagnostics = list(
          residual_normality = list(
            statistic = residual_normality$statistic,
            p_value = residual_normality$p.value,
            is_normal = residual_normality$p.value > 0.05
          ),
          homoscedasticity = list(
            statistic = bp_test$ChiSquare,
            p_value = bp_test$p,
            is_homoscedastic = bp_test$p > 0.05
          ),
          multicollinearity = as.list(vif_values)
        ),
        predictions = list(
          prediction_interval = as.list(prediction),
          confidence_interval = as.list(confidence)
        ),
        residuals_summary = list(
          mean = mean(residuals),
          sd = sd(residuals),
          min = min(residuals),
          max = max(residuals)
        )
      )
    } else if (model_type == "logistic_regression") {
      # Logistic regression
      formula_str <- paste(target, "~", paste(features, collapse = " + "))
      formula_obj <- as.formula(formula_str)
      
      # Fit model
      model <- glm(formula_obj, data = data, family = binomial())
      
      # Model summary
      summary_model <- summary(model)
      
      # Calculate odds ratios
      coef_values <- coef(model)
      odds_ratios <- exp(coef_values)
      
      # Calculate confidence intervals for odds ratios
      conf_int <- confint(model)
      odds_ratio_ci <- exp(conf_int)
      
      result <- list(
        model_type = "Logistic Regression",
        formula = formula_str,
        coefficients = as.list(coef_values),
        odds_ratios = as.list(odds_ratios),
        odds_ratio_ci = as.list(odds_ratio_ci),
        aic = AIC(model),
        null_deviance = model$null.deviance,
        residual_deviance = model$deviance,
        p_value = summary_model$coefficients[, 4]
      )
    }
    
    result$timestamp <- Sys.time()
    result$seed <- 123
    
    result
    
  }, error = function(e) {
    list(error = paste("Error in regress:", e$message))
  })
}

#* @post /correlation
#* @serializer json
function(req) {
  tryCatch({
    body <- req$body
    data <- as.data.frame(body$data)
    columns <- body$columns
    method <- body$method %||% "pearson"
    
    if (nrow(data) == 0) {
      return(list(error = "No data provided"))
    }
    
    # Select only numeric columns
    numeric_data <- data[columns]
    numeric_data <- numeric_data[, sapply(numeric_data, is.numeric)]
    
    if (ncol(numeric_data) < 2) {
      return(list(error = "Need at least 2 numeric variables"))
    }
    
    # Calculate correlation matrix
    cor_matrix <- cor(numeric_data, method = method, use = "complete.obs")
    
    # Calculate p-values for correlations
    p_values <- matrix(NA, nrow = ncol(numeric_data), ncol = ncol(numeric_data))
    for (i in 1:ncol(numeric_data)) {
      for (j in 1:ncol(numeric_data)) {
        if (i != j) {
          test_result <- cor.test(numeric_data[, i], numeric_data[, j], method = method)
          p_values[i, j] <- test_result$p.value
        }
      }
    }
    
    # Create detailed correlation results
    correlation_results <- list()
    for (i in 1:ncol(numeric_data)) {
      for (j in 1:ncol(numeric_data)) {
        if (i != j) {
          var1 <- colnames(numeric_data)[i]
          var2 <- colnames(numeric_data)[j]
          key <- paste(var1, var2, sep = "_")
          
          correlation_results[[key]] <- list(
            variable1 = var1,
            variable2 = var2,
            correlation = cor_matrix[i, j],
            p_value = p_values[i, j],
            is_significant = p_values[i, j] < 0.05,
            interpretation = ifelse(p_values[i, j] < 0.05,
                                 "Significant correlation",
                                 "No significant correlation")
          )
        }
      }
    }
    
    list(
      correlation_matrix = as.matrix(cor_matrix),
      p_values = as.matrix(p_values),
      correlation_results = correlation_results,
      method = method,
      timestamp = Sys.time(),
      seed = 123
    )
    
  }, error = function(e) {
    list(error = paste("Error in correlation:", e$message))
  })
}

#* @post /plot
#* @serializer png
function(req) {
  tryCatch({
    body <- req$body
    plot_type <- body$plot_type
    data <- as.data.frame(body$data)
    variables <- body$variables
    
    if (plot_type == "histogram") {
      p <- ggplot(data, aes_string(x = variables$x)) +
        geom_histogram(bins = 30, fill = "steelblue", alpha = 0.7) +
        theme_minimal() +
        labs(title = paste("Histogram of", variables$x))
      
    } else if (plot_type == "scatter") {
      p <- ggplot(data, aes_string(x = variables$x, y = variables$y)) +
        geom_point(alpha = 0.6) +
        geom_smooth(method = "lm", se = TRUE) +
        theme_minimal() +
        labs(title = paste("Scatter plot:", variables$x, "vs", variables$y))
      
    } else if (plot_type == "boxplot") {
      p <- ggplot(data, aes_string(x = variables$group, y = variables$value)) +
        geom_boxplot(fill = "steelblue", alpha = 0.7) +
        theme_minimal() +
        labs(title = paste("Box plot:", variables$value, "by", variables$group))
    }
    
    print(p)
    
  }, error = function(e) {
    # Return error plot
    plot(1, 1, type = "n", axes = FALSE, xlab = "", ylab = "")
    text(1, 1, paste("Error:", e$message), col = "red", cex = 1.5)
  })
}

# Helper function for default values
`%||%` <- function(x, y) if (is.null(x)) y else x
