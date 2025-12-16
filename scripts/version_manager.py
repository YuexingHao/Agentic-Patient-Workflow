#!/usr/bin/env python3
"""
Version management utility for dataset versioning.

Supports semantic versioning and version metadata tracking.
"""

import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from dotenv import load_dotenv

from utils.logging_config import setup_logging
from utils.s3_storage import S3Storage

# Load environment variables
load_dotenv()

# Configure logging (centralized)
setup_logging()
logger = logging.getLogger(__name__)


class VersionManager:
    """Manages dataset versions with semantic versioning support.
    
    NOTE (legacy parameter)
    -----------------------
    - Historically, versions were tracked alongside local “data directories”.
    - In the current architecture, **all version metadata is stored in S3**
      under the configured raw bucket, and the ``data_directory`` argument
      is kept only for backwards compatibility and *is not used*.
    """

    SEMANTIC_VERSION_PATTERN = re.compile(
        r"^(\d+)\.(\d+)\.(\d+)(?:-([\w\-]+))?(?:\+([\w\-]+))?$"
    )

    def __init__(self, category: str, data_directory: str = "data"):
        """
        Initialize the version manager.
        
        Args:
            category: Dataset category name.
            data_directory: DEPRECATED. Previously used for local storage;
                now ignored because versions are stored in S3 metadata under
                the raw S3 bucket.
        """
        import warnings

        self.category = category
        # ``data_directory`` is intentionally unused – version
        # information lives in S3 only. Warn if callers rely on it so it
        # can be safely removed in a future major version.
        if data_directory != "data":
            warnings.warn(
                "VersionManager(data_directory=...) is deprecated and ignored; "
                "version metadata is stored in S3 only.",
                DeprecationWarning,
                stacklevel=2,
            )
        self.s3_storage = S3Storage()

    def get_current_version(self) -> Optional[str]:
        """
        Get the current version for the dataset.

        Returns:
            Current version string or None if no version exists
        """
        versions = self._load_versions()
        if not versions:
            return None

        # Get the latest version
        sorted_versions = self._sort_versions(versions.keys())
        return sorted_versions[-1] if sorted_versions else None

    def create_version(
        self,
        version_type: str = "minor",
        change_summary: str = "",
        breaking_changes: bool = False,
        tags: Optional[List[str]] = None,
    ) -> str:
        """
        Create a new version based on the current version.

        Args:
            version_type: Type of version increment ('major', 'minor', 'patch')
            change_summary: Description of changes in this version
            breaking_changes: Whether this version contains breaking changes
            tags: Optional list of tags for this version

        Returns:
            New version string
        """
        current_version = self.get_current_version()
        if current_version is None:
            new_version = "1.0.0"
        else:
            new_version = self._increment_version(current_version, version_type)

        # Create version metadata
        version_metadata = {
            "version": new_version,
            "created_at": datetime.now().isoformat(),
            "created_by": self._get_user_info(),
            "change_summary": change_summary or f"Version {new_version}",
            "breaking_changes": breaking_changes,
            "parent_version": current_version,
            "tags": tags or [],
        }

        # Save version metadata
        versions = self._load_versions()
        versions[new_version] = version_metadata
        self._save_versions(versions)

        logger.info(f"Created version {new_version} for category {self.category}")
        return new_version

    def set_version(self, version: str, metadata: Optional[Dict] = None) -> None:
        """
        Set a specific version with optional metadata.

        Args:
            version: Version string (e.g., "1.2.3")
            metadata: Optional version metadata
        """
        if not self._is_valid_semantic_version(version):
            raise ValueError(f"Invalid semantic version: {version}")

        versions = self._load_versions()
        version_metadata = metadata or {}
        version_metadata.update(
            {
                "version": version,
                "created_at": datetime.now().isoformat(),
                "created_by": self._get_user_info(),
            }
        )
        versions[version] = version_metadata
        self._save_versions(versions)

        logger.info(f"Set version {version} for category {self.category}")

    def get_version_metadata(self, version: Optional[str] = None) -> Optional[Dict]:
        """
        Get metadata for a specific version.

        Args:
            version: Version string. If None, returns current version metadata.

        Returns:
            Version metadata dictionary or None
        """
        if version is None:
            version = self.get_current_version()
            if version is None:
                return None

        versions = self._load_versions()
        return versions.get(version)

    def list_versions(self) -> List[str]:
        """
        List all versions for the dataset.

        Returns:
            List of version strings, sorted from oldest to newest
        """
        versions = self._load_versions()
        return self._sort_versions(versions.keys())

    def _increment_version(self, current_version: str, version_type: str) -> str:
        """
        Increment a semantic version.

        Args:
            current_version: Current version string
            version_type: Type of increment ('major', 'minor', 'patch')

        Returns:
            New version string
        """
        match = self.SEMANTIC_VERSION_PATTERN.match(current_version)
        if not match:
            raise ValueError(f"Invalid semantic version format: {current_version}")

        major, minor, patch = (
            int(match.group(1)),
            int(match.group(2)),
            int(match.group(3)),
        )

        if version_type == "major":
            major += 1
            minor = 0
            patch = 0
        elif version_type == "minor":
            minor += 1
            patch = 0
        elif version_type == "patch":
            patch += 1
        else:
            raise ValueError(
                f"Invalid version type: {version_type}. Must be 'major', 'minor', or 'patch'"
            )

        return f"{major}.{minor}.{patch}"

    def _is_valid_semantic_version(self, version: str) -> bool:
        """Check if a version string is valid semantic version."""
        return bool(self.SEMANTIC_VERSION_PATTERN.match(version))

    def _sort_versions(self, versions: List[str]) -> List[str]:
        """
        Sort versions in ascending order.

        Args:
            versions: List of version strings

        Returns:
            Sorted list of versions
        """

        def version_key(v: str) -> Tuple[int, ...]:
            match = self.SEMANTIC_VERSION_PATTERN.match(v)
            if not match:
                return (0, 0, 0)
            return (int(match.group(1)), int(match.group(2)), int(match.group(3)))

        return sorted(versions, key=version_key)

    def _load_versions(self) -> Dict[str, Dict]:
        """Load versions from S3."""
        try:
            if self.s3_storage.file_exists(self.category, "metadata", "versions.json"):
                return self.s3_storage.download_data(
                    self.category, "metadata", "versions.json"
                )
            return {}
        except Exception as e:
            logger.warning(f"Failed to load versions from S3: {e}")
            return {}

    def _save_versions(self, versions: Dict[str, Dict]) -> None:
        """Save versions to S3."""
        self.s3_storage.upload_data(
            versions, self.category, "metadata", "versions.json"
        )

    def _get_user_info(self) -> str:
        """Get user information for version metadata."""
        import os

        user = os.getenv("USER") or os.getenv("USERNAME") or "unknown"
        email = os.getenv("USER_EMAIL", "")
        if email:
            return f"{user} <{email}>"
        return user


def main():
    """CLI interface for version management."""
    import argparse

    parser = argparse.ArgumentParser(description="Manage dataset versions")
    parser.add_argument("category", help="Dataset category name")
    parser.add_argument(
        "--create", choices=["major", "minor", "patch"], help="Create new version"
    )
    parser.add_argument("--set", help="Set specific version")
    parser.add_argument("--list", action="store_true", help="List all versions")
    parser.add_argument("--current", action="store_true", help="Show current version")
    parser.add_argument("--summary", help="Change summary for new version")
    parser.add_argument(
        "--breaking",
        action="store_true",
        help="Mark version as having breaking changes",
    )
    parser.add_argument("--tags", nargs="+", help="Tags for version")

    args = parser.parse_args()

    manager = VersionManager(args.category)

    if args.create:
        version = manager.create_version(
            version_type=args.create,
            change_summary=args.summary or "",
            breaking_changes=args.breaking,
            tags=args.tags,
        )
        print(f"Created version: {version}")
    elif args.set:
        manager.set_version(args.set)
        print(f"Set version: {args.set}")
    elif args.list:
        versions = manager.list_versions()
        print(f"Versions for {args.category}:")
        for v in versions:
            metadata = manager.get_version_metadata(v)
            print(f"  {v}: {metadata.get('change_summary', 'No description')}")
    elif args.current:
        version = manager.get_current_version()
        if version:
            metadata = manager.get_version_metadata(version)
            print(f"Current version: {version}")
            if metadata:
                print(f"  Created: {metadata.get('created_at', 'Unknown')}")
                print(f"  Summary: {metadata.get('change_summary', 'No description')}")
        else:
            print("No version set")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
