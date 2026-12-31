//> using scala 3
@main def check() = {
  import Library._
  val books = List(Book("a", 300, None), Book("b", 101, Some("x")))
  assert(totalPages(books) == 401)
  assert(averagePages(books) == 200.5)
  assert(averagePages(Nil) == 0)
  assert(author(books(0)) == "Unknown")
  assert(longest(books).get.title == "a")
  assert(longest(Nil).isEmpty)
  assert(isLong(books(0)))
  println("RIGHT")
}
