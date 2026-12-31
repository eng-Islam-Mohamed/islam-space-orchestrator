class Trip(val stops: MutableList<String>) {
    var price: Int? = null

    fun first(): String = stops[1]

    fun total(people: Int): Int = price!! * people

    fun priceEach(people: Int): Double = (price!! / people).toDouble()

    fun removeStop(name: String) {
        for (stop in stops) if (stop == name) stops.remove(stop)
    }

    fun discount(percent: Int): Int = price!! - price!! * percent

    fun isLong(): Boolean = stops.size > 5 || stops.size < 5
}
