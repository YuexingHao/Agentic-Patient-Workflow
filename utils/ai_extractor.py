#!/usr/bin/env python3
"""
AI extraction utility for processing medical data files.

Provides OpenAI integration for extracting and structuring data from files.
"""

import json
import logging
import os
from typing import Any, Dict, List, Optional

from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import after dotenv to ensure env vars are loaded
from utils.logging_config import setup_logging

# Configure logging (centralized)
setup_logging()
logger = logging.getLogger(__name__)


class AIExtractor:
    """Utility class for AI-powered data extraction."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ):
        """
        Initialize AI extractor with OpenAI client.

        Args:
            api_key: OpenAI API key (defaults to env var)
            model: AI model to use (defaults to env var or "gpt-4")
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model or os.getenv("AI_MODEL", "gpt-4")

        if not self.api_key:
            raise ValueError(
                "OpenAI API key not found. Please set OPENAI_API_KEY environment variable."
            )

        # Initialize OpenAI client
        self.client = OpenAI(api_key=self.api_key)
        logger.info(f"Initialized AI extractor with model: {self.model}")

    def extract_data_items(
        self,
        file_content: str,
        upload_category: str,
        filename: str,
        prompt_template: Optional[str] = None,
        classification_hint: Optional[str] = None,
        max_tokens: int = 4000,
        temperature: float = 0.1,  # Low temperature for consistent extraction
    ) -> List[Dict[str, Any]]:
        """
        Extract and classify data items from file content using AI.

        Args:
            file_content: Content of the file to process
            upload_category: Upload category (determines prompt template)
            filename: Original filename (for context)
            prompt_template: Optional custom prompt template
            max_tokens: Maximum tokens for response
            temperature: Temperature for AI generation (lower = more consistent)

        Returns:
            List of extracted and classified data items
        """
        self._validate_content_length(file_content)

        # Get prompt template for this category
        if prompt_template is None:
            prompt_template = self._get_prompt_template(upload_category)

        # Format prompt with file content
        prompt = prompt_template.format(
            filename=filename,
            upload_category=upload_category,
            classification_hint=classification_hint or "None",
            file_content=file_content,
        )

        response_text = None
        try:
            logger.info(f"Extracting data from {filename} using {self.model}")

            # Call OpenAI API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a medical data extraction specialist. You are able to differentiate between different types of medical data proficiently. Extract and classify medical data accurately according to the provided schema. If you are unsure about the classification, do not classify the data as we are optimizing for having a very high quality dataset.",
                    },
                    {"role": "user", "content": prompt},
                ],
                max_tokens=max_tokens,
                temperature=temperature,
                response_format={"type": "json_object"},  # Force JSON response
            )

            # Parse response
            if not response.choices or not response.choices[0].message.content:
                raise ValueError("Empty response from OpenAI API")

            response_text = response.choices[0].message.content
            result = json.loads(response_text)

            # Extract data items from response
            data_items = result.get("data_items", [])
            if not isinstance(data_items, list):
                # If response is a single item, wrap it in a list
                data_items = [data_items] if data_items else []
            
            # Filter out None or empty items
            data_items = [item for item in data_items if item and isinstance(item, dict)]

            logger.info(f"Extracted {len(data_items)} data items from {filename}")
            return data_items

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse AI response as JSON: {e}")
            if response_text:
                logger.error(f"Response was: {response_text[:500]}")
            raise ValueError(f"AI returned invalid JSON: {e}")
        except Exception as e:
            logger.error(f"AI extraction failed: {e}")
            raise

    def _get_prompt_template(self, upload_category: str) -> str:
        """
        Get prompt template for a given upload category.

        Args:
            upload_category: Upload category

        Returns:
            Prompt template string
        """
        from config.ai_prompts import get_prompt_template

        return get_prompt_template(upload_category)

    def extract_with_retry(
        self,
        file_content: str,
        upload_category: str,
        filename: str,
        max_retries: int = 3,
        **kwargs,
    ) -> List[Dict[str, Any]]:
        """
        Extract data with retry logic for handling rate limits and transient errors.

        Args:
            file_content: Content of the file to process
            upload_category: Upload category
            filename: Original filename
            max_retries: Maximum number of retry attempts
            **kwargs: Additional arguments for extract_data_items

        Returns:
            List of extracted data items
        """
        import time

        for attempt in range(max_retries):
            try:
                return self.extract_data_items(
                    file_content, upload_category, filename, **kwargs
                )
            except Exception as e:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    logger.warning(
                        f"Extraction failed (attempt {attempt + 1}/{max_retries}): {e}. Retrying in {wait_time}s..."
                    )
                    time.sleep(wait_time)
                else:
                    logger.error(f"Extraction failed after {max_retries} attempts: {e}")
                    raise

        return []  # Should never reach here

    def classify_document(
        self,
        file_content: str,
        upload_category: str,
        filename: str,
    ) -> Dict[str, Any]:
        """
        Classify a document before extraction (primary_type + content_category).
        """
        self._validate_content_length(file_content)

        prompt = (
            "You are classifying a medical data file before extraction.\n\n"
            f"File: {filename}\n"
            f"Upload category: {upload_category}\n\n"
            "Return a JSON object with:\n"
            "- primary_type: structured | unstructured_text | semi_structured\n"
            "- content_category: one of the valid categories for this upload category\n"
            "- reasoning: short reason\n\n"
            "Content:\n"
            f"{file_content}"
        )

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "Classify medical data accurately. Return only JSON.",
                },
                {"role": "user", "content": prompt},
            ],
            max_tokens=500,
            temperature=0,
            response_format={"type": "json_object"},
        )

        if not response.choices or not response.choices[0].message.content:
            raise ValueError("Empty response from OpenAI API during classification")

        try:
            return json.loads(response.choices[0].message.content)
        except json.JSONDecodeError as e:
            raise ValueError(f"Classification returned invalid JSON: {e}")

    def _validate_content_length(self, file_content: str) -> None:
        max_chars = int(os.getenv("AI_MAX_CONTENT_CHARS", "50000"))
        if len(file_content) > max_chars:
            raise ValueError(
                f"File content exceeds max length ({len(file_content)} > {max_chars}). "
                "Increase AI_MAX_CONTENT_CHARS or reduce file size."
            )
