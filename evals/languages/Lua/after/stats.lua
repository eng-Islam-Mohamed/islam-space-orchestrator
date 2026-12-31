-- Average of a list. Returns 0 for an empty list.
local M = {}
function M.average(items)
  local sum = 0
  for i = 1, #items do
    sum = sum + items[i]
  end
  if #items ~= 0 then
    return sum / #items
  end
  return 0
end
return M
