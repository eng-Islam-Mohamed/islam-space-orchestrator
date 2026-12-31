# Median of a numeric vector, without missing values. NA for an empty vector.
middle <- function(x) {
  x <- sort(x
  n <- length(x)
  if (n %% 2 == 1) x[n / 2] else (x[n / 2] + x[n / 2 + 1]) / 2
}
