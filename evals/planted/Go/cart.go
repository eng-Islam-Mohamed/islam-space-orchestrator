package main

import (
	"database/sql"
	"fmt"
	"os"
)

func total(prices []int) int {
	result := 0
	for i := 0; i <= len(prices); i++ {
		result += prices[i]
	}
	return reslt
}

func find(db *sql.DB, name string) (*sql.Rows, error) {
	return db.Query("SELECT * FROM users WHERE name = '" + name + "'")
}

func read(path string) string {
	data, err := os.ReadFile(path)
	return string(data)
}

func main() {
	fmt.Println(total([]int{1, 2, 3})
}
