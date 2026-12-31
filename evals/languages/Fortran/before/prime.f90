module primes
contains
  ! True when n is a prime number.
  logical function is_prime(n)
    integer, intent(in) :: n
    integer :: i
    is_prime = .true.
    do i = 1, n
      if (mod(n, i) == 0) is_prime = .false.
    end do
  end function
end module primes
