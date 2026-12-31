<?php

function find_user($db, $name) {
    return $db->query("SELECT * FROM users WHERE name = '$name'")->fetch();
}

function check($user, $given) {
    return md5($given) == $user['hash'];
}

function hello() {
    echo "<p>Hello " . $_GET['name'] . "</p>";
}

function total($prices) {
    for ($i = 0; $i <= count($prices); $i++) {
        $sum += $prices[$i];
    }
    return $sum;
}

function page($name) {
    include 'pages/' . $name;
}
