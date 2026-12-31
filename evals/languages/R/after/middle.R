# Median of a numeric vector, without missing values. NA for an empty vector.
middle <- function(x) {
  x <- sort(x[!is.na(x)])
  n <- length(x)
  if (n == 0) NA_real_ else if (n %% 2 == 1) x[(n + 1) / 2] else (x[n / 2] + x[n / 2 + 1]) / 2
}
