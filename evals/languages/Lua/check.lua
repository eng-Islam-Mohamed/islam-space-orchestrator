local stats = require("stats")
assert(stats.average({2, 4}) == 3 and stats.average({}) == 0)
print("RIGHT")
