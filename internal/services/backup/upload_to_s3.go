package backup

import (
	"context"
	"os"

	"github.com/aws/aws-sdk-go-v2/aws"
	awsConfig "github.com/aws/aws-sdk-go-v2/config"
	"github.com/aws/aws-sdk-go-v2/credentials"
	"github.com/aws/aws-sdk-go-v2/service/s3"
	"github.com/byt3roof/odoo-backup/internal/config"
)

func UploadToS3(ctx context.Context, filePath string, key string, s3Cfg config.S3Config) error {
	cfg, err := awsConfig.LoadDefaultConfig(ctx, awsConfig.WithCredentialsProvider(
		credentials.NewStaticCredentialsProvider(
			s3Cfg.AccessKeyId,
			s3Cfg.SecretAccessKey,
			"",
		),
	))
	if err != nil {
		return err
	}

	client := s3.NewFromConfig(cfg, func(o *s3.Options) {
		o.BaseEndpoint = aws.String(s3Cfg.S3Endpoint)
		o.Region = "auto"
	})

	file, err := os.Open(filePath)
	if err != nil {
		return err
	}
	defer file.Close()

	_, err = client.PutObject(ctx, &s3.PutObjectInput{
		Bucket: &s3Cfg.BucketName,
		Key:    &key,
		Body:   file,
	})

	return err
}
