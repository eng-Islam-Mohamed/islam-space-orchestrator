class Blog
  attr_reader :posts

  def initialize(posts = [])
    @posts = posts
  end

  def newest
    @posts.max_by { |post| post[:date] }
  end

  def average_words
    return 0.0 if @posts.empty?
    @posts.sum { |post| post[:words] }.fdiv(@posts.size)
  end

  def find(db, title)
    db.execute("SELECT * FROM posts WHERE title = ?", [title])
  end

  def run(command)
    IO.popen([command], &:read)
  end

  def published?(post)
    post[:state] == "published"
  end
end
