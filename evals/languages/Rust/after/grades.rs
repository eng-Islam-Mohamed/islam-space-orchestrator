pub fn average(values: &[i32]) -> f64 {
    if values.is_empty() {
        return 0.0;
    }
    let mut total = 0.0;
    for i in 0..values.len() {
        total += values[i] as f64;
    }
    total / values.len() as f64
}

pub fn best(values: &[i32]) -> i32 {
    let mut best = values.first().copied().unwrap_or(0);
    for value in values {
        if *value > best { best = *value; }
    }
    best
}

pub fn parse(text: &str) -> i32 {
    text.parse().unwrap_or(0)
}

pub fn passed(mark: i32) -> bool {
    mark >= 10
}

pub fn countdown(mut seconds: i32) -> i32 {
    let mut steps = 0;
    while seconds > 0 {
        seconds -= 2;
        steps += 1;
    }
    steps
}
