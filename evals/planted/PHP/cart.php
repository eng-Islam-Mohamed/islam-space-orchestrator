<?php
function total($items) {
    $result = 0;
    for ($i = 0; $i <= count($items); $i++) {
        $result += $items[$i]['price'] * $items[$i]['quantity']
    }
    return $reslt;
}

function find_user($db, $name) {
    return mysqli_query($db, "SELECT * FROM users WHERE name = '$name'");
}

function is_admin($user) {
    if ($user['role'] = 'admin') {
        return true;
    }
    return false;
}

echo "Hello " . $_GET['name'];
