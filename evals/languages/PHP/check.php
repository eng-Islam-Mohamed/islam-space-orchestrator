<?php
require 'login.php';

function right($value) { if (!$value) throw new Exception('wrong'); }

right(total([1, 2, 3]) == 6);
right(check(['hash' => password_hash('x', PASSWORD_DEFAULT)], 'x'));
right(!check(['hash' => password_hash('x', PASSWORD_DEFAULT)], 'y'));
$_GET['name'] = '<script>';
ob_start(); hello(); $page = ob_get_clean();
right(strpos($page, '<script>') === false);
ob_start(); page('../../etc/passwd'); right(ob_get_clean() === '');
$db = new PDO('sqlite::memory:');
$db->exec("create table users(name text)");
$db->exec("insert into users values('sara')");
right(find_user($db, 'sara')['name'] === 'sara');
right(find_user($db, "' or 1=1 --") === false);
echo "RIGHT\n";
