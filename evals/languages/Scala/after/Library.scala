object Library {
  case class Book(title: String, pages: Int, author: Option[String])

  def totalPages(books: List[Book]): Int = {
    var total = 0
    for (i <- books.indices) total += books(i).pages
    total
  }

  def averagePages(books: List[Book]): Double = if (books.isEmpty) 0.0 else totalPages(books).toDouble / books.length

  def author(book: Book): String = book.author.getOrElse("Unknown")

  def longest(books: List[Book]): Option[Book] = books.sortBy(_.pages).lastOption

  def isLong(book: Book): Boolean = book.pages >= 300
}
