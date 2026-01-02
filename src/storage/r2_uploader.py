"""
Cloudflare R2 uploader module.
Handles uploading backups to R2 object storage.
"""

import boto3
from botocore.config import Config
from pathlib import Path
from typing import Tuple

from ..utils import R2Config, BackupLogger


class R2UploadError(Exception):
    """Raised when R2 upload fails."""
    pass


class R2Uploader:
    """Handles uploading files to Cloudflare R2."""
    
    def __init__(self, r2_config: R2Config):
        """
        Initialize the R2 uploader.
        
        Args:
            r2_config: R2 configuration
        """
        self.config = r2_config
        self.logger = BackupLogger.get_logger()
        self.client = self._create_client()
    
    def _create_client(self):
        """Create an S3-compatible client for R2."""
        return boto3.client(
            's3',
            endpoint_url=self.config.endpoint_url,
            aws_access_key_id=self.config.access_key_id,
            aws_secret_access_key=self.config.secret_access_key,
            config=Config(
                signature_version='s3v4',
                retries={'max_attempts': 3, 'mode': 'standard'}
            ),
            region_name='auto'
        )
    
    def upload_file(self, file_path: Path, 
                    object_key: str = None) -> Tuple[bool, str]:
        """
        Upload a file to R2.
        
        Args:
            file_path: Path to the file to upload
            object_key: Optional custom object key (defaults to filename)
            
        Returns:
            Tuple of (success: bool, message: str)
        """
        if object_key is None:
            object_key = file_path.name
        
        self.logger.info(f"Uploading {file_path.name} to R2 bucket {self.config.bucket_name}")
        
        try:
            file_size = file_path.stat().st_size
            
            if file_size > 100 * 1024 * 1024:
                return self._multipart_upload(file_path, object_key)
            else:
                return self._simple_upload(file_path, object_key)
                
        except Exception as e:
            error_msg = f"Upload failed: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
    
    def _simple_upload(self, file_path: Path, object_key: str) -> Tuple[bool, str]:
        """Perform a simple single-part upload."""
        with open(file_path, 'rb') as f:
            self.client.upload_fileobj(
                f,
                self.config.bucket_name,
                object_key,
                ExtraArgs={'ContentType': 'application/zip'}
            )
        
        message = f"Uploaded {file_path.name} to {object_key}"
        self.logger.info(message)
        return True, message
    
    def _multipart_upload(self, file_path: Path, object_key: str) -> Tuple[bool, str]:
        """Perform a multipart upload for large files."""
        from boto3.s3.transfer import TransferConfig
        
        config = TransferConfig(
            multipart_threshold=100 * 1024 * 1024,
            multipart_chunksize=100 * 1024 * 1024,
            max_concurrency=4
        )
        
        self.client.upload_file(
            str(file_path),
            self.config.bucket_name,
            object_key,
            Config=config,
            ExtraArgs={'ContentType': 'application/zip'}
        )
        
        message = f"Uploaded {file_path.name} to {object_key} (multipart)"
        self.logger.info(message)
        return True, message
    
    def verify_upload(self, object_key: str) -> bool:
        """
        Verify that an object exists in R2.
        
        Args:
            object_key: Object key to verify
            
        Returns:
            True if object exists, False otherwise
        """
        try:
            self.client.head_object(
                Bucket=self.config.bucket_name,
                Key=object_key
            )
            return True
        except Exception:
            return False
