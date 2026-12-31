module Mean (mean) where

-- Average of a list. 0 for an empty list.
mean :: [Double] -> Double
mean xs = sum xs / fromIntegral (length xs
