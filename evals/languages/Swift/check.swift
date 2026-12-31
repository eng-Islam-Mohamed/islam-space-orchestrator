func right(_ value: Bool) { if !value { fatalError("wrong") } }

var player = Player(name: "x", scores: [10, 20])
right(player.best() == 20)
right(player.average() == 15)
right(player.score(at: 9) == 0)
player.addBonus(percent: 10)
right(player.scores == [11, 22])
right(Player.level(from: "x") == 0)
right(Player(name: "y", scores: []).average() == 0)
print("RIGHT")
