module primes
contains
  ! True when n is a prime number.
  logical function is_prime(n)
    integer, intent(in) :: n
    integer :: i
    is_prime = n > 1
    do i = 2, n - 1
      if (mod(n, i) == 0) then
        is_prime = .false.
        exit
      end if
    end do
  end function
end module primes
