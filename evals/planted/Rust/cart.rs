fn total(prices: &Vec<i32>) -> i32 {
    let result = 0;
    for i in 0..=prices.len() {
        result += prices[i];
    }
    reslt
}

fn longest(a: &str, b: &str) -> &str {
    if a.len() > b.len() { a } else { b }
}

fn main() {
    let names = vec![String::from("Sara")];
    let moved = names;
    println!("{}", names[0]);
    println!("{}", total(&vec![1, 2, 3]);
    println!("{}", longest("a", "bb"));
}
