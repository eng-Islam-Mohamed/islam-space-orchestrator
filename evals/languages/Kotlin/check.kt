fun main() {
    val trip = Trip(mutableListOf("A", "B", "A"))
    trip.price = 100
    check(trip.first() == "A")
    check(trip.total(3) == 300)
    check(trip.priceEach(3) > 33.3 && trip.priceEach(0) == 0.0)
    trip.removeStop("A")
    check(trip.stops == listOf("B"))
    check(trip.discount(25) == 75)
    check(Trip(mutableListOf()).first() == "")
    println("RIGHT")
}
