package backup

import (
	"archive/tar"
	"compress/gzip"
	"fmt"
	"io"
	"log"
	"os"
	"path/filepath"

	"github.com/byt3roof/odoo-backup/internal/config"
	initSSH "github.com/byt3roof/odoo-backup/internal/services/ssh"
)

func GetFilestore(filestorePath string) {
	cfg, err := config.LoadConfig()

	parentDir := cfg.FilestrPth
	tarFileName := "filestore.tar.gz"
	extractDir := "./filestore"

	cmd := fmt.Sprintf("tar -C %s -cz .", parentDir)

	localFile, err := os.Create(tarFileName)
	if err != nil {
		log.Fatalf("Failed to create file: %v", err)
	}
	defer localFile.Close()

	fmt.Println("Compressing and downloading filestore...")

	err = initSSH.StreamRemoteOutput(cfg, cmd, localFile)
	if err != nil {
		log.Fatalf("Filestore download failed: %v", err)
	}

	localFile.Close()

	tarGzFile, err := os.Open(tarFileName)
	if err != nil {
		log.Fatalf("Failed to open .tar.gz: %v", err)
	}
	defer tarGzFile.Close()

	gzipReader, err := gzip.NewReader(tarGzFile)
	if err != nil {
		log.Fatalf("Failed to create gzip reader: %v", err)
	}
	defer gzipReader.Close()

	tarReader := tar.NewReader(gzipReader)

	if err := os.MkdirAll(extractDir, 0755); err != nil {
		log.Fatalf("Failed to create decompress directory: %v", err)
	}

	for {
		header, err := tarReader.Next()
		if err != nil {
			break
		}
		if err != nil {
			log.Fatalf("Failed to read tar header: %v", err)
		}

		targetPath := filepath.Join(extractDir, header.Name)

		switch header.Typeflag {
		case tar.TypeDir:
			if err := os.MkdirAll(targetPath, os.FileMode(header.Mode)); err != nil {
				log.Fatalf("Failed to create directory %s: %v", targetPath, err)
			}

		case tar.TypeReg:
			if err := os.MkdirAll(filepath.Dir(targetPath), 0755); err != nil {
				log.Fatalf("Failed to create parent directoy: %v", err)
			}

			outFile, err := os.OpenFile(targetPath, os.O_CREATE|os.O_WRONLY|os.O_TRUNC, os.FileMode(header.Mode))
			if err != nil {
				log.Fatalf("Failed to create file %s: %v", targetPath, err)
			}

			if _, err := io.Copy(outFile, tarReader); err != nil {
				log.Fatalf("Failed to write file %s: %v", targetPath, err)
			}

			outFile.Close()
			fmt.Printf("Extracted: %s\n", header.Name)
		}
	}

	gzipReader.Close()
	tarGzFile.Close()

	if err := os.Remove(tarFileName); err != nil {
		log.Fatalf("Failed to remove temporary .tar.gz file: %v", err)
	} else {
		fmt.Println(".tar.gz file removed.")
	}

	fmt.Println("Filestore saved!")
}
