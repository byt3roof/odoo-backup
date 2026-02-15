package backup

import (
	"fmt"
	"log"
	"strings"

	"github.com/byt3roof/odoo-backup/internal/config"
	initSSH "github.com/byt3roof/odoo-backup/internal/services/ssh"
)

type Manifest struct {
	OdooDump     string            `json:"odoo_dump"`
	DbName       string            `json:"db_name"`
	Version      string            `json:"version"`
	VersionInfo  []interface{}     `json:"version_info"`
	MajorVersion string            `json:"major_version"`
	PgVersion    string            `json:"pg_version"`
	Modules      map[string]string `json:"modules"`
}

func CreateManifest() {
	cfg, err := config.LoadConfig()
	if err != nil {
		log.Fatalf("Error loading config: %v", err)
	}

	queries := map[string]string{
		"postgres_version":  "SELECT version();",
		"odoo_version":      "SELECT latest_version FROM ir_module_module WHERE name = 'base' LIMIT 1;",
		"installed_modules": "SELECT name, latest_version FROM ir_module_module WHERE state = 'installed' ORDER BY name;",
	}

	results := make(map[string]string)

	fmt.Println("Executing manifest queries")

	for key, sql := range queries {
		cmd := fmt.Sprintf("docker exec -e PGPASSWORD='%s' %s psql -U odoo -d whit3roof -t -A -c \"%s\"", cfg.FilestrPth, cfg.DBName, sql)

		output, err := initSSH.ConnectToServer(cfg, cmd)
		if err != nil {
			log.Printf("Warning: Query [%s] failed: %v", key, err)
			continue
		}

		results[key] = strings.TrimSpace(output)
	}

	pgVersion := results["postgres_version"]
	fields := strings.Fields(pgVersion)

	fmt.Println("Modules Found:")
	fmt.Println(results["installed_modules"])

	if len(fields) > 1 {
		version := fields[1]
		fmt.Printf("Postgres Version: %s\n", version)
	}

	fmt.Printf("Odoo Version: %s\n", results["odoo_version"])
}
