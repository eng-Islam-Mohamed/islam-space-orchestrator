include!("grades.rs");

fn main() {
    assert_eq!(average(&[1, 2]), 1.5);
    assert_eq!(average(&[]), 0.0);
    assert_eq!(best(&[-5, -2]), -2);
    assert_eq!(parse("x"), 0);
    assert_eq!(parse("7"), 7);
    assert!(passed(10) && !passed(9));
    assert_eq!(countdown(5), 3);
    println!("RIGHT");
}
