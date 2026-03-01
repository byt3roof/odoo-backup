package main

import (
	"context"
	"fmt"
	"time"

	"github.com/byt3roof/odoo-backup/internal/config"
	"github.com/byt3roof/odoo-backup/internal/db"
	"github.com/byt3roof/odoo-backup/internal/services/backup"
	"github.com/byt3roof/odoo-backup/internal/services/notifications"
)

func main() {
	ctx := context.Background()

	cfg, _ := config.LoadConfig()

	client, err := db.MongoConnection(ctx)
	if err != nil {
		panic(err)
	}
	defer client.Disconnect(ctx)

	results, err := db.FetchCollection(ctx, client, "odoo", "instances", 10)
	if err != nil {
		notiErr := notifications.SendBackupNotification(cfg, "", 0, err, false)
		if notiErr != nil {
			fmt.Printf("failed to deliver notification: %v", notiErr)
		}

		panic(err)
	}

	for _, doc := range results {
		backup.CreateZip(backup.OdooInstanceData{
			ContainerName: doc["db_container_name"].(string),
			DbName:        doc["odoo_db"].(string),
			DbUser:        "odoo",
			DbPassword:    doc["db_password"].(string),
			FilestorePath: doc["filestore_path"].(string),
			InstanceName:  doc["instance"].(string),
		})
	}

	fmt.Println("Backup process took: ", elapsed)
}
