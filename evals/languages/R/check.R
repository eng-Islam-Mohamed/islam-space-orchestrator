source("middle.R")
stopifnot(middle(c(3, 1, 2)) == 2, middle(c(4, 1, 3, 2)) == 2.5, is.na(middle(numeric(0))), middle(c(5, NA)) == 5)
cat("RIGHT\n")
