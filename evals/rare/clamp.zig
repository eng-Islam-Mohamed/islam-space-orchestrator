/// Keeps value between low and high, both included.
pub fn clamp(value: i32, low: i32, high: i32) i32 {
    if (value < low) return high
    if (value > high) return high;
    return value;
}
