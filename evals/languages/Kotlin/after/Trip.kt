class Trip(val stops: MutableList<String>) {
    var price: Int? = null

    fun first(): String = stops.firstOrNull() ?: ""

    fun total(people: Int): Int = (price ?: 0) * people

    fun priceEach(people: Int): Double = if (people <= 0) 0.0 else (price ?: 0).toDouble() / people

    fun removeStop(name: String) {
        stops.removeAll { it == name }
    }

    fun discount(percent: Int): Int = (price ?: 0) * (100 - percent.coerceIn(0, 100)) / 100

    fun isLong(): Boolean = stops.size > 5
}
