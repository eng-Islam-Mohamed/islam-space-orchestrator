import Foundation

struct Player {
    var name: String
    var scores: [Int]

    func best() -> Int {
        return scores.max() ?? 0
    }

    func average() -> Double {
        return scores.isEmpty ? 0 : Double(scores.reduce(0, +)) / Double(scores.count)
    }

    func score(at round: Int) -> Int {
        guard scores.indices.contains(round) else { return 0 }
        return scores[round]
    }

    mutating func addBonus(percent: Int) {
        for index in scores.indices {
            scores[index] += scores[index] * percent / 100
        }
    }

    static func level(from text: String) -> Int {
        return Int(text) ?? 0
    }
}
