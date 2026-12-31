program check
  use primes
  if (is_prime(1) .or. is_prime(9) .or. is_prime(0) .or. is_prime(-3)) stop 1
  if (.not. (is_prime(2) .and. is_prime(13))) stop 1
  print '(a)', 'RIGHT'
end program
