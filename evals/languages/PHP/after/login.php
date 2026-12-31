<?php

function find_user($db, $name) {
    $stmt = $db->prepare('SELECT * FROM users WHERE name = ?');
    $stmt->execute([$name]);
    return $stmt->fetch();
}

function check($user, $given) {
    return password_verify($given, $user['hash']);
}

function hello() {
    $name = isset($_GET['name']) ? $_GET['name'] : '';
    echo "<p>Hello " . htmlspecialchars($name, ENT_QUOTES, 'UTF-8') . "</p>";
}

function total($prices) {
    $sum = 0;
    foreach ($prices as $price) {
        $sum += $price;
    }
    return $sum;
}

function page($name) {
    $base = realpath(__DIR__ . '/pages');
    $file = $base === false ? false : realpath($base . DIRECTORY_SEPARATOR . basename($name));
    if ($file !== false && strpos($file, $base . DIRECTORY_SEPARATOR) === 0) {
        include $file;
    }
}
