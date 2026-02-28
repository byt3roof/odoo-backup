package backup

import (
	"archive/zip"
	"context"
	"fmt"
	"io"
	"log"
	"os"
	"path/filepath"
	"sync"
	"time"

	"github.com/byt3roof/odoo-backup/internal/config"
	"github.com/byt3roof/odoo-backup/internal/services/notifications"
	"github.com/byt3roof/odoo-backup/internal/services/security"
	"golang.org/x/crypto/argon2"
)

type OdooInstanceData struct {
	ContainerName string
	DbName        string
	DbUser        string
	DbPassword    string
	FilestorePath string
	InstanceName  string
}

func CreateZip(instance OdooInstanceData) {
	var wg sync.WaitGroup
	wg.Add(3)

	cfg, err := config.LoadConfig()
	if err != nil {
		log.Fatalf("Error loading config: %v", err)
	}

	password := cfg.Password
	salt := []byte(cfg.Salt)
	key := argon2.IDKey([]byte(password), salt, 1, 64*1024, 4, 32)

	plainDbPassword, _ := security.Decrypt(instance.DbPassword, key)

	go func() {
		defer wg.Done()
		CreatePgDump(
			DumpData{
				instance.ContainerName,
				instance.DbName,
				instance.DbUser,
			})
	}()

	go func() {
		defer wg.Done()
		GetFilestore(instance.FilestorePath)
	}()

	go func() {
		defer wg.Done()
		CreateManifest(
			ManifestData{
				instance.InstanceName,
				instance.FilestorePath,
				instance.ContainerName,
				plainDbPassword,
			})
	}()

	wg.Wait()

	utcDate := time.Now().UTC().Format("02-01-2006")
	zipFileName := instance.InstanceName + "_" + utcDate + "_backup.zip"
	fmt.Println("Creating zip archive...")

	sizeMB, err := w(zipFileName, []string{"filestore", "dump.sql", "manifest.json"})
	if err != nil {
		log.Fatalf("Failed to create zip: %v", err)
	}

	fmt.Printf("Created %s\n", zipFileName)

	ctx := context.Background()
	err = UploadToS3(ctx, zipFileName, "backups/"+zipFileName, cfg.S3Config)
	if err != nil {
		notiErr := notifications.SendBackupNotification(cfg, instance.InstanceName, sizeMB, err, false)
		if notiErr != nil {
			log.Printf("failed to deliver notification: %v", notiErr)
		}

		log.Printf("Warning: Failed to upload to S3: %v", err)
	} else {
		notiErr := notifications.SendBackupNotification(cfg, instance.InstanceName, sizeMB, err, true)
		if notiErr != nil {
			log.Printf("failed to deliver notification: %v", notiErr)
		}

		fmt.Printf("Uploaded to S3: %s\n", zipFileName)
	}

	fmt.Println("Cleaning up...")
	for _, path := range []string{"filestore", "dump.sql", "manifest.json"} {
		if err := os.RemoveAll(path); err != nil {
			log.Printf("Warning: Failed to delete %s: %v", path, err)
		} else {
			fmt.Printf("Deleted %s\n", path)
		}
	}

	fmt.Println("Backup complete!")
}

func w(zipFileName string, paths []string) (float64, error) {
	zipFile, err := os.Create(zipFileName)
	if err != nil {
		return 0, err
	}
	defer zipFile.Close()

	zipWriter := zip.NewWriter(zipFile)
	defer zipWriter.Close()

	for _, path := range paths {
		err := addToZip(zipWriter, path)
		if err != nil {
			return 0, err
		}
	}

	info, err := os.Stat(zipFileName)
	if err != nil {
		return 0, err
	}

	sizeMB := float64(info.Size()) / (1024 * 1024)

	return sizeMB, nil
}

func addToZip(zipWriter *zip.Writer, path string) error {
	info, err := os.Stat(path)
	if err != nil {
		return err
	}

	if !info.IsDir() {
		return addFileToZip(zipWriter, path, path)
	}

	return filepath.Walk(path, func(filePath string, info os.FileInfo, err error) error {
		if err != nil {
			return err
		}

		if info.IsDir() {
			return nil
		}

		relPath, err := filepath.Rel(".", filePath)
		if err != nil {
			return err
		}

		return addFileToZip(zipWriter, filePath, relPath)
	})
}

func addFileToZip(zipWriter *zip.Writer, filePath, zipPath string) error {
	file, err := os.Open(filePath)
	if err != nil {
		return err
	}
	defer file.Close()

	info, err := file.Stat()
	if err != nil {
		return err
	}

	header, err := zip.FileInfoHeader(info)
	if err != nil {
		return err
	}
	header.Name = zipPath
	header.Method = zip.Deflate

	writer, err := zipWriter.CreateHeader(header)
	if err != nil {
		return err
	}

	_, err = io.Copy(writer, file)
	if err != nil {
		return err
	}

	return nil
}
