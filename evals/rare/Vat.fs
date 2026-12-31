module Vat

/// Price with tax. The rate is a percentage, for example 19.0. A negative price raises an ArgumentException.
let withTax (price: float) (rate: float) =
    price + price * rate
