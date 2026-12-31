class Blog
  attr_reader :posts

  def initialize(posts = [])
    @posts = posts
  end

  def newest
    @posts.sort_by { |post| post[:date] }.first
  end

  def average_words
    @posts.sum { |post| post[:words] } / @posts.size
  end

  def find(db, title)
    db.execute("SELECT * FROM posts WHERE title = '#{title}'")
  end

  def run(command)
    `#{command}`
  end

  def published?(post)
    post[:state] = "published"
  end
end
