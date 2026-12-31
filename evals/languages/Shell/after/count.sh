#!/bin/sh
# Prints how many .txt files the folder $1 holds. Says 'no folder' and ends with 1 if it does not exist.
if [ ! -d "$1" ]; then
  echo "no folder"
  exit 1
fi
n=0
for f in "$1"/*.txt; do
  [ -e "$f" ] || continue
  n=$((n + 1))
done
echo "$n"
