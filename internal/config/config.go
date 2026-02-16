package config

import (
	"fmt"
	"os"

	"github.com/joho/godotenv"
)

type Config struct {
	SSHUser     string
	SSHPassword string
	RemoteAddr  string
	TargetDir   string
	FilestrPth  string
	DBName      string
	DBPassword  string
	Instance    string
}

func LoadConfig() (*Config, error) {
	err := godotenv.Load()
	if err != nil {
		return nil, fmt.Errorf("Error loading .env file")
	}

	cfg := &Config{
		SSHUser:     os.Getenv("SSH_USER"),
		SSHPassword: os.Getenv("SSH_PASSWORD"),
		RemoteAddr:  os.Getenv("REMOTE_ADDR"),
		TargetDir:   os.Getenv("TARGET_ROUTE"),
		FilestrPth:  os.Getenv("FILESTORE_PATH"),
		DBName:      os.Getenv("DB_NAME"),
		DBPassword:  os.Getenv("DB_PASSWORD"),
		Instance:    os.Getenv("INSTANCE"),
	}

	return cfg, nil
}
