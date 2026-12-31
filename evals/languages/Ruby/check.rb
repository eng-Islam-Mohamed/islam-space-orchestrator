require_relative 'blog'

def right(value) = value || raise('wrong')

blog = Blog.new([{date: 1, words: 3, state: 'published'}, {date: 5, words: 4, state: 'draft'}])
right blog.newest[:date] == 5
right blog.average_words == 3.5
right Blog.new.average_words == 0
right blog.published?(blog.posts[0])
right !blog.published?(blog.posts[1])
answer = begin
  blog.run('true; echo reached')
rescue SystemCallError
  ''
end
right !answer.include?('reached')
puts 'RIGHT'
