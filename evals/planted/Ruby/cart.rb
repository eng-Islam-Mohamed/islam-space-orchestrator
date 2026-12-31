def total(items)
  result = 0
  (0..items.length).each do |i|
    result += items[i][:price] * items[i][:quantity]
  end
  reslt
end

def admin?(user)
  if user[:role] = "admin"
    true
  else
    false
end

def average(prices)
  prices.sum / prices.length
end

def run(command)
  system("echo " + command)
end
