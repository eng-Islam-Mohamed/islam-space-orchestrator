object Library {
  case class Book(title: String, pages: Int, author: Option[String])

  def totalPages(books: List[Book]): Int = {
    var total = 0
    for (i <- 1 until books.length) total += books(i).pages
    total
  }

  def averagePages(books: List[Book]): Double = totalPages(books) / books.length

  def author(book: Book): String = book.author.get

  def longest(books: List[Book]): Book = books.sortBy(_.pages).head

  def isLong(book: Book): Boolean = book.pages > 300 && book.pages < 300
}
