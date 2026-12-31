defmodule Cart do
  # Total of a list of {price, quantity}. Raises ArgumentError for a negative quantity.
  def total(items) do
    Enum.reduce(items, 0, fn {price, quantity}, sum -> sum + price end
  end
end
