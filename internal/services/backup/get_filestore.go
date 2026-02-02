package backup

import (
	"fmt"
	"log"
	"os"

	"github.com/byt3roof/odoo-backup/internal/config"
	initSSH "github.com/byt3roof/odoo-backup/internal/services/ssh"
)

func GetFilestore() {
	cfg, err := config.LoadConfig()

	parentDir := cfg.FilestrPth
	targetDir := cfg.TargetDir

	cmd := fmt.Sprintf("tar -C %s -cz %s", parentDir, targetDir)

	localFire, err := os.Create("whit3roof.tar.gz")
	if err != nil {
		log.Fatalf("Failed to create file: %v", err)
	}
	defer localFire.Close()

	fmt.Println("Compressing and downloading filestore...")

	err = initSSH.StreamRemoteOutput(cfg, cmd, localFire)
	if err != nil {
		log.Fatalf("Filestore download failed: %v", err)
	}

	fmt.Println("Filestore saved as whit3roof.tar.gz")
}
