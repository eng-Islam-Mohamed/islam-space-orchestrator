mkdir 'a b' e
touch 'a b/1.txt' 'a b/2 x.txt' 'a b/c.md'
answer="$(sh ./count.sh 'a b'; echo $?; sh ./count.sh e; echo $?; sh ./count.sh none; echo $?)"
[ "$(echo $answer)" = "2 0 0 0 no folder 1" ] && echo RIGHT
