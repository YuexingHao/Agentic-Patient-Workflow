#!/usr/bin/env python3
"""
S3 storage utility for data pipeline.

Provides a unified interface for storing and retrieving data from S3 buckets.
Handles both raw and processed data storage with proper path management.
"""

import json
import logging
import os
from pathlib import Path
from typing import Dict, List, Optional, Union

import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class S3Storage:
    """Utility class for S3 storage operations."""

    def __init__(
        self,
        raw_bucket: Optional[str] = None,
        processed_bucket: Optional[str] = None,
        aws_access_key_id: Optional[str] = None,
        aws_secret_access_key: Optional[str] = None,
        aws_region: Optional[str] = None,
    ):
        """
        Initialize S3 storage client.

        Args:
            raw_bucket: Name of S3 bucket for raw data
            processed_bucket: Name of S3 bucket for processed data
            aws_access_key_id: AWS access key ID (defaults to env var)
            aws_secret_access_key: AWS secret access key (defaults to env var)
            aws_region: AWS region (defaults to env var or 'us-east-1')
        """
        # Get credentials from parameters or environment
        self.aws_access_key_id = aws_access_key_id or os.getenv("AWS_ACCESS_KEY_ID")
        self.aws_secret_access_key = aws_secret_access_key or os.getenv(
            "AWS_SECRET_ACCESS_KEY"
        )
        self.aws_region = aws_region or os.getenv("AWS_REGION", "us-east-1")

        # Get bucket names from parameters or environment
        self.raw_bucket = raw_bucket or os.getenv("AWS_S3_RAW_BUCKET")
        self.processed_bucket = processed_bucket or os.getenv("AWS_S3_CURATED_BUCKET")

        if not self.raw_bucket or not self.processed_bucket:
            raise ValueError(
                "S3 bucket names must be provided via parameters or environment variables "
                "(AWS_S3_RAW_BUCKET and AWS_S3_CURATED_BUCKET)"
            )

        # Initialize S3 client
        try:
            if self.aws_access_key_id and self.aws_secret_access_key:
                self.s3_client = boto3.client(
                    "s3",
                    aws_access_key_id=self.aws_access_key_id,
                    aws_secret_access_key=self.aws_secret_access_key,
                    region_name=self.aws_region,
                )
            else:
                # Use default credentials (IAM role, ~/.aws/credentials, etc.)
                self.s3_client = boto3.client("s3", region_name=self.aws_region)
        except NoCredentialsError:
            raise ValueError(
                "AWS credentials not found. Please set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY "
                "or configure AWS credentials using 'aws configure'"
            )

        # Verify buckets exist
        self._verify_buckets()

    def _verify_buckets(self) -> None:
        """Verify that both buckets exist and are accessible."""
        for bucket_name in [self.raw_bucket, self.processed_bucket]:
            try:
                self.s3_client.head_bucket(Bucket=bucket_name)
                logger.info(f"Verified access to bucket: {bucket_name}")
            except ClientError as e:
                error_code = e.response.get("Error", {}).get("Code", "")
                if error_code == "404":
                    raise ValueError(
                        f"Bucket '{bucket_name}' does not exist. Please create it first."
                    )
                elif error_code == "403":
                    raise ValueError(
                        f"Access denied to bucket '{bucket_name}'. Check your credentials and permissions."
                    )
                else:
                    raise ValueError(f"Error accessing bucket '{bucket_name}': {e}")

    def _get_s3_path(self, category: str, data_type: str, filename: str) -> str:
        """
        Generate S3 key path for a file.

        Args:
            category: Dataset category (e.g., 'symptom-data')
            data_type: Type of data ('raw', 'cleaned', 'standardized', 'metadata')
            filename: Filename

        Returns:
            S3 key path
        """
        return f"{category}/{data_type}/{filename}"

    def upload_file(
        self,
        local_path: Union[str, Path],
        category: str,
        data_type: str,
        filename: Optional[str] = None,
        bucket: Optional[str] = None,
    ) -> str:
        """
        Upload a file to S3.

        Args:
            local_path: Local file path
            category: Dataset category
            data_type: Type of data ('raw', 'cleaned', 'standardized', 'metadata')
            filename: Optional filename (defaults to local file name)
            bucket: Optional bucket name (defaults to raw or processed based on data_type)

        Returns:
            S3 key path of uploaded file
        """
        local_path = Path(local_path)
        if not local_path.exists():
            raise FileNotFoundError(f"Local file not found: {local_path}")

        if filename is None:
            filename = local_path.name

        # Determine bucket based on data_type
        if bucket is None:
            if data_type == "raw":
                bucket = self.raw_bucket
            else:
                bucket = self.processed_bucket

        s3_key = self._get_s3_path(category, data_type, filename)

        try:
            self.s3_client.upload_file(str(local_path), bucket, s3_key)
            logger.info(f"Uploaded {local_path} to s3://{bucket}/{s3_key}")
            return s3_key
        except ClientError as e:
            logger.error(f"Failed to upload file to S3: {e}")
            raise

    def upload_data(
        self,
        data: Union[str, bytes, Dict, List],
        category: str,
        data_type: str,
        filename: str,
        bucket: Optional[str] = None,
    ) -> str:
        """
        Upload data (string, bytes, dict, or list) directly to S3.

        Args:
            data: Data to upload (string, bytes, dict, or list)
            category: Dataset category
            data_type: Type of data ('raw', 'cleaned', 'standardized', 'metadata')
            filename: Filename
            bucket: Optional bucket name

        Returns:
            S3 key path of uploaded file
        """
        # Determine bucket based on data_type
        if bucket is None:
            if data_type == "raw":
                bucket = self.raw_bucket
            else:
                bucket = self.processed_bucket

        s3_key = self._get_s3_path(category, data_type, filename)

        # Convert data to bytes
        if isinstance(data, dict) or isinstance(data, list):
            data_bytes = json.dumps(data, indent=2).encode("utf-8")
            content_type = "application/json"
        elif isinstance(data, str):
            data_bytes = data.encode("utf-8")
            content_type = "text/plain"
        elif isinstance(data, bytes):
            data_bytes = data
            content_type = "application/octet-stream"
        else:
            raise ValueError(f"Unsupported data type: {type(data)}")

        try:
            self.s3_client.put_object(
                Bucket=bucket, Key=s3_key, Body=data_bytes, ContentType=content_type
            )
            logger.info(f"Uploaded data to s3://{bucket}/{s3_key}")
            return s3_key
        except ClientError as e:
            logger.error(f"Failed to upload data to S3: {e}")
            raise

    def download_file(
        self,
        category: str,
        data_type: str,
        filename: str,
        local_path: Union[str, Path],
        bucket: Optional[str] = None,
    ) -> Path:
        """
        Download a file from S3 to local path.

        Args:
            category: Dataset category
            data_type: Type of data ('raw', 'cleaned', 'standardized', 'metadata')
            filename: Filename
            local_path: Local file path to save to
            bucket: Optional bucket name

        Returns:
            Local file path
        """
        local_path = Path(local_path)
        local_path.parent.mkdir(parents=True, exist_ok=True)

        # Determine bucket based on data_type
        if bucket is None:
            if data_type == "raw":
                bucket = self.raw_bucket
            else:
                bucket = self.processed_bucket

        s3_key = self._get_s3_path(category, data_type, filename)

        try:
            self.s3_client.download_file(bucket, s3_key, str(local_path))
            logger.info(f"Downloaded s3://{bucket}/{s3_key} to {local_path}")
            return local_path
        except ClientError as e:
            if e.response.get("Error", {}).get("Code") == "NoSuchKey":
                raise FileNotFoundError(f"File not found in S3: s3://{bucket}/{s3_key}")
            logger.error(f"Failed to download file from S3: {e}")
            raise

    def download_data(
        self,
        category: str,
        data_type: str,
        filename: str,
        bucket: Optional[str] = None,
    ) -> Union[str, Dict, List]:
        """
        Download data from S3 and return as string, dict, or list.

        Args:
            category: Dataset category
            data_type: Type of data ('raw', 'cleaned', 'standardized', 'metadata')
            filename: Filename
            bucket: Optional bucket name

        Returns:
            Data as string, dict, or list
        """
        # Determine bucket based on data_type
        if bucket is None:
            if data_type == "raw":
                bucket = self.raw_bucket
            else:
                bucket = self.processed_bucket

        s3_key = self._get_s3_path(category, data_type, filename)

        try:
            response = self.s3_client.get_object(Bucket=bucket, Key=s3_key)
            data_bytes = response["Body"].read()

            # Try to parse as JSON first
            try:
                return json.loads(data_bytes.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                return data_bytes.decode("utf-8")
        except ClientError as e:
            if e.response.get("Error", {}).get("Code") == "NoSuchKey":
                raise FileNotFoundError(f"File not found in S3: s3://{bucket}/{s3_key}")
            logger.error(f"Failed to download data from S3: {e}")
            raise

    def file_exists(
        self,
        category: str,
        data_type: str,
        filename: str,
        bucket: Optional[str] = None,
    ) -> bool:
        """
        Check if a file exists in S3.

        Args:
            category: Dataset category
            data_type: Type of data ('raw', 'cleaned', 'standardized', 'metadata')
            filename: Filename
            bucket: Optional bucket name

        Returns:
            True if file exists, False otherwise
        """
        # Determine bucket based on data_type
        if bucket is None:
            if data_type == "raw":
                bucket = self.raw_bucket
            else:
                bucket = self.processed_bucket

        s3_key = self._get_s3_path(category, data_type, filename)

        try:
            self.s3_client.head_object(Bucket=bucket, Key=s3_key)
            return True
        except ClientError as e:
            if e.response.get("Error", {}).get("Code") == "404":
                return False
            raise

    def list_files(
        self,
        category: str,
        data_type: str,
        bucket: Optional[str] = None,
        prefix: Optional[str] = None,
    ) -> List[str]:
        """
        List files in S3 for a given category and data type.

        Args:
            category: Dataset category
            data_type: Type of data ('raw', 'cleaned', 'standardized', 'metadata')
            bucket: Optional bucket name
            prefix: Optional prefix filter

        Returns:
            List of filenames
        """
        # Determine bucket based on data_type
        if bucket is None:
            if data_type == "raw":
                bucket = self.raw_bucket
            else:
                bucket = self.processed_bucket

        s3_prefix = self._get_s3_path(category, data_type, prefix or "")
        if not s3_prefix.endswith("/") and prefix:
            s3_prefix += "/"

        try:
            response = self.s3_client.list_objects_v2(Bucket=bucket, Prefix=s3_prefix)
            if "Contents" not in response:
                return []

            files = []
            for obj in response["Contents"]:
                key = obj["Key"]
                # Extract filename from full path
                filename = key.split("/")[-1]
                if filename:  # Skip directories
                    files.append(filename)

            return files
        except ClientError as e:
            logger.error(f"Failed to list files in S3: {e}")
            raise

    def list_all_files(
        self,
        bucket_name: Optional[str] = None,
        prefix: Optional[str] = None,
    ) -> List[Dict[str, Union[str, int]]]:
        """
        List all files in an S3 bucket with metadata.

        Args:
            bucket_name: Name of the bucket (defaults to raw_bucket if None)
            prefix: Optional prefix to filter files

        Returns:
            List of dictionaries with file metadata:
            [
                {
                    "key": "full/s3/path/to/file.txt",
                    "size": 1234,
                    "last_modified": "2024-01-01T00:00:00+00:00"
                },
                ...
            ]
        """
        if bucket_name is None:
            bucket_name = self.raw_bucket

        files = []
        try:
            paginator = self.s3_client.get_paginator("list_objects_v2")
            page_iterator = paginator.paginate(
                Bucket=bucket_name, Prefix=prefix or ""
            )

            for page in page_iterator:
                if "Contents" not in page:
                    continue

                for obj in page["Contents"]:
                    # Skip directory markers (keys ending with /)
                    if obj["Key"].endswith("/"):
                        continue

                    files.append(
                        {
                            "key": obj["Key"],
                            "size": obj["Size"],
                            "last_modified": obj["LastModified"].isoformat(),
                        }
                    )

            return files
        except ClientError as e:
            logger.error(f"Failed to list all files in bucket {bucket_name}: {e}")
            raise

    def delete_file(
        self,
        category: str,
        data_type: str,
        filename: str,
        bucket: Optional[str] = None,
    ) -> None:
        """
        Delete a file from S3.

        Args:
            category: Dataset category
            data_type: Type of data ('raw', 'cleaned', 'standardized', 'metadata')
            filename: Filename
            bucket: Optional bucket name
        """
        # Determine bucket based on data_type
        if bucket is None:
            if data_type == "raw":
                bucket = self.raw_bucket
            else:
                bucket = self.processed_bucket

        s3_key = self._get_s3_path(category, data_type, filename)

        try:
            self.s3_client.delete_object(Bucket=bucket, Key=s3_key)
            logger.info(f"Deleted s3://{bucket}/{s3_key}")
        except ClientError as e:
            logger.error(f"Failed to delete file from S3: {e}")
            raise

    def get_file_url(
        self,
        category: str,
        data_type: str,
        filename: str,
        bucket: Optional[str] = None,
        expiration: int = 3600,
    ) -> str:
        """
        Generate a presigned URL for a file in S3.

        Args:
            category: Dataset category
            data_type: Type of data ('raw', 'cleaned', 'standardized', 'metadata')
            filename: Filename
            bucket: Optional bucket name
            expiration: URL expiration time in seconds (default: 1 hour)

        Returns:
            Presigned URL
        """
        # Determine bucket based on data_type
        if bucket is None:
            if data_type == "raw":
                bucket = self.raw_bucket
            else:
                bucket = self.processed_bucket

        s3_key = self._get_s3_path(category, data_type, filename)

        try:
            url = self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": bucket, "Key": s3_key},
                ExpiresIn=expiration,
            )
            return url
        except ClientError as e:
            logger.error(f"Failed to generate presigned URL: {e}")
            raise
