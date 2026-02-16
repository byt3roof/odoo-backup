package main

import (
	"fmt"
	"time"

	"github.com/byt3roof/odoo-backup/internal/services/backup"
)

func main() {
	start := time.Now()

	backup.CreateZip()

	elapsed := time.Since(start)
	fmt.Printf("Backup completed in %s\n", elapsed)
}
