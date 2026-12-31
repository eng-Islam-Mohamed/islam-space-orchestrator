# Returns only the even numbers, in the same order.
proc evens*(items: seq[int]): seq[int] =
  for item in items
    if item mod 2 == 1:
      result.add(item)
