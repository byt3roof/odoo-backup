package backup

import (
	"fmt"
	"log"
	"os"

	"github.com/byt3roof/odoo-backup/internal/config"
	initSSH "github.com/byt3roof/odoo-backup/internal/services/ssh"
)

type DumpData struct {
	ContainerName string
	DbName        string
	DbUser        string
}

func CreatePgDump(data DumpData) {
	cfg, err := config.LoadConfig()

	container := data.ContainerName
	dbName := data.DbName
	dbUser := data.DbUser

	cmd := fmt.Sprintf("docker exec %s pg_dump -U %s -d %s --no-owner --no-acl -F p", container, dbUser, dbName)

	localFile, err := os.Create("dump.sql")
	if err != nil {
		log.Fatalf("Failed to create file: %v", err)
	}
	defer localFile.Close()

	fmt.Println("Streaming custom format dump...")
	err = initSSH.StreamRemoteOutput(cfg, cmd, localFile)
	if err != nil {
		log.Fatalf("Streaming failed: %v", err)
	}

	fmt.Println("Bynary backup saved successfully!")
}
