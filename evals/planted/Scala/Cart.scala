object Cart {
  def total(prices: List[Int]): Int = {
    val result = 0
    for (i <- 0 to prices.length) {
      result += prices(i)
    }
    reslt
  }

  def first(names: List[String]): String = names.head

  def average(sum: Int, count: Int): Double = sum / count

  def main(args: Array[String]): Unit = {
    println(total(List(1, 2, 3))
    println(first(List()))
  }
}
