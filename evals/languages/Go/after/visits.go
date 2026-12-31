package visits

import (
	"database/sql"
	"os"
)

type Counter struct{ seen map[string]int }

func (c *Counter) Add(page string) { c.seen[page]++ }

func New() Counter { return Counter{seen: make(map[string]int)} }

func Average(values []int) int {
	total := 0
	for i := range values {
		total += values[i]
	}
	if len(values) == 0 {
		return 0
	}
	return total / len(values)
}

func Read(path string) string {
	data, err := os.ReadFile(path)
	if err != nil {
		return ""
	}
	return string(data)
}

func User(db *sql.DB, name string) (*sql.Rows, error) {
	return db.Query("SELECT * FROM users WHERE name = ?", name)
}
