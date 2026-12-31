# Moves the first item of a list to its end. An empty list stays empty.
proc rotate {items} {
    return [concat [lrange $items 1 end] [lindex $items 1]
}
