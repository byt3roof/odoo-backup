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
	DBPassword  string
	Password    string
	Salt        string
	S3Config
	DiscordWebhook string
}

type S3Config struct {
	AccessKeyId     string
	SecretAccessKey string
	S3Endpoint      string
	BucketName      string
}

func LoadConfig() (*Config, error) {
	err := godotenv.Load()
	if err != nil {
		return nil, fmt.Errorf("error loading .env file")
	}

	cfg := &Config{
		SSHUser:     os.Getenv("SSH_USER"),
		SSHPassword: os.Getenv("SSH_PASSWORD"),
		RemoteAddr:  os.Getenv("REMOTE_ADDR"),
		DBPassword:  os.Getenv("DB_PASSWORD"),
		Password:    os.Getenv("PASSWORD"),
		Salt:        os.Getenv("SALT"),
		S3Config: S3Config{
			AccessKeyId:     os.Getenv("ACCESS_KEY_ID"),
			SecretAccessKey: os.Getenv("SECRET_ACCESS_KEY"),
			S3Endpoint:      os.Getenv("S3_ENDPOINT"),
			BucketName:      os.Getenv("BUCKET_NAME"),
		},
		DiscordWebhook: os.Getenv("DISCORD_WEBHOOK"),
	}

	return cfg, nil
}
