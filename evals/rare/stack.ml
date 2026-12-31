(* Sum of the positive numbers of a list. 0 for an empty list. *)
let rec sum_positive items =
  match items with
  | x :: rest -> if x > 0 then sum_positive rest else x + sum_positive rest
