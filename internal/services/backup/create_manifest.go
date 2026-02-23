package backup

import (
	"encoding/json"
	"fmt"
	"log"
	"os"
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

type ManifestData struct {
	InstanceName  string
	FilestorePath string
	DbName        string
	DbPassword    string
}

func CreateManifest(data ManifestData) {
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
		cmd := fmt.Sprintf("docker exec -e PGPASSWORD='%s' %s psql -U odoo -d whit3roof -t -A -c \"%s\"", data.DbPassword, data.DbName, sql)

		output, err := initSSH.ConnectToServer(cfg, cmd)
		if err != nil {
			log.Printf("Warning: Query [%s] failed: %v", key, err)
			continue
		}

		results[key] = strings.TrimSpace(output)
	}

	pgFields := strings.Fields(results["postgres_version"])
	pgVer := "unknown"
	if len(pgFields) > 1 {
		pgVer = pgFields[1]
	}

	moduleMap := parseModules(results["installed_modules"])

	manifest := Manifest{
		OdooDump:     "1",
		DbName:       data.InstanceName,
		Version:      results["odoo_version"],
		VersionInfo:  []interface{}{19, 0, 0, "final", 0, ""},
		MajorVersion: getMajorVersion(results["odoo_version"]),
		PgVersion:    pgVer,
		Modules:      moduleMap,
	}

	file, err := json.MarshalIndent(manifest, "", "    ")
	if err != nil {
		log.Fatalf("Error marshaling manifest to JSON: %v", err)
	}

	err = os.WriteFile("manifest.json", file, 0644)
	if err != nil {
		log.Fatalf("Error writing manifest.json: %v", err)
	}

	fmt.Println("Successfully created manifest.json")
}

func parseModules(raw string) map[string]string {
	mods := make(map[string]string)
	lines := strings.Split(raw, "\n")

	for _, line := range lines {
		parts := strings.Split(line, "|")

		if len(parts) == 2 {
			mods[strings.TrimSpace(parts[0])] = strings.TrimSpace(parts[1])
		}
	}

	return mods
}

func getMajorVersion(version string) string {
	parts := strings.Split(version, ".")

	if len(parts) >= 2 {
		return parts[0] + "." + parts[1]
	}

	return version
}
