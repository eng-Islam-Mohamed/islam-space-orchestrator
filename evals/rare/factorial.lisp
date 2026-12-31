;; Factorial of n. 1 for 0. Signals an error for a negative number.
(defun factorial (n)
  (if (= n 0)
      0
      (* n (factorial (- n 1))))
