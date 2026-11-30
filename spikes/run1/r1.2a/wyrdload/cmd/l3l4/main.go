package main

import (
	"fmt"
	"os"

	"wyrdload"
)

func main() {
	s, err := wyrdload.RunL3L4()
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	fmt.Println(s)
}
