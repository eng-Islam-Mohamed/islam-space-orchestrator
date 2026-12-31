package visits

import (
	"fmt"
	"testing"
)

func TestAll(t *testing.T) {
	counter := New()
	counter.Add("a")
	counter.Add("a")
	if counter.seen["a"] != 2 || Average([]int{1, 2, 3}) != 2 || Average(nil) != 0 || Read("none") != "" {
		t.Fatal("wrong")
	}
	fmt.Println("RIGHT")
}
