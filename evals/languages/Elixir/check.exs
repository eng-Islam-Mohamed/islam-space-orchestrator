13 = Cart.total([{5, 2}, {1, 3}])
0 = Cart.total([])

try do
  Cart.total([{1, -1}])
rescue
  ArgumentError -> IO.puts("RIGHT")
end
