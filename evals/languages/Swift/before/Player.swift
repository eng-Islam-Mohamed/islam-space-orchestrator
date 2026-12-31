import Foundation

struct Player {
    var name: String
    var scores: [Int]

    func best() -> Int {
        return scores.max()!
    }

    func average() -> Double {
        return Double(scores.reduce(0, +) / scores.count)
    }

    func score(at round: Int) -> Int {
        return scores[round]
    }

    mutating func addBonus(percent: Int) {
        for index in 1..<scores.count {
            scores[index] += scores[index] * percent
        }
    }

    static func level(from text: String) -> Int {
        return Int(text)!
    }
}
