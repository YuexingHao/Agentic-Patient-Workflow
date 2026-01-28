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

# JSON Schema for structured output
JSON_SCHEMA = {
    "name": "medical_data_extraction",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "data_items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "source_file": {"type": "string"},
                        "upload_category": {"type": "string"},
                        "primary_type": {"type": "string"},
                        "secondary_type": {"type": "string"},
                        "content_category": {"type": "string"},
                        "code": {"type": ["string", "null"]},
                        "description": {"type": ["string", "null"]},
                        "term": {"type": ["string", "null"]},
                        "test_name": {"type": ["string", "null"]},
                        "test_value": {"type": ["string", "null"]},
                        "numeric_value": {"type": ["number", "null"]},
                        "text_value": {"type": ["string", "null"]},
                        "patient_id": {"type": ["string", "null"]},
                        "visit_date": {"type": ["string", "null"]},
                        "drug_name": {"type": ["string", "null"]},
                        "disease": {"type": ["string", "null"]},
                        "metadata": {
                            "type": "object",
                            "properties": {
                                "extraction_confidence": {"type": ["number", "null"]},
                                "processed_at": {"type": ["string", "null"]},
                                "uploaded_at": {"type": ["string", "null"]}
                            },
                            "required": [],
                            "additionalProperties": True
                        }
                    },
                    "required": ["source_file", "upload_category"],
                    "additionalProperties": True
                }
            }
        },
        "required": ["data_items"],
        "additionalProperties": False
    }
}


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
        max_tokens: int = 8000,  # Increased for larger files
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
        # Get prompt template for this category
        if prompt_template is None:
            prompt_template = self._get_prompt_template(upload_category)

        # Format prompt with file content
        # Note: We send the ENTIRE file content as-is - no parsing, no processing
        prompt = prompt_template.format(
            filename=filename,
            upload_category=upload_category,
            classification_hint=classification_hint or "None",
            file_content=file_content,
        )
        
        logger.info(f"Sending {len(file_content)} chars to OpenAI")

        response_text = None
        try:
            logger.info(f"Extracting data from {filename} using {self.model}")

            # Call OpenAI API
            logger.info(f"Calling OpenAI API with model: {self.model}, max_tokens: {max_tokens}")
            response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a medical data extraction specialist. Transform the input file data into the target schema format. The input file may have a completely different structure - your job is to intelligently map the input data to the target schema fields. Return ONLY valid JSON - no markdown, no explanations, no extra text.",
                        },
                        {"role": "user", "content": prompt},
                    ],
                    max_tokens=max_tokens,
                    temperature=temperature,
                    response_format={"type": "json_object"},
                )

            # Parse response
            if not response.choices or not response.choices[0].message.content:
                raise ValueError("Empty response from OpenAI API")

            response_text = response.choices[0].message.content
            logger.info(f"OpenAI response received (length: {len(response_text)} chars)")
            
            # Log first and last 500 chars for debugging
            logger.debug(f"Response start: {response_text[:500]}")
            logger.debug(f"Response end: {response_text[-500:]}")
            
            # Simple JSON parsing - just extract first complete JSON object if needed
            try:
                result = self._parse_json_response(response_text)
                logger.info("Successfully parsed JSON response")
            except (ValueError, json.JSONDecodeError) as e:
                error_msg = str(e)
                logger.error(f"Failed to parse JSON response: {error_msg}")
                logger.error(f"Full response (first 2000 chars): {response_text[:2000]}")
                logger.error(f"Full response (last 2000 chars): {response_text[-2000:]}")
                raise

            # Extract data items from response
            data_items = result.get("data_items", [])
            if not isinstance(data_items, list):
                # If response is a single item, wrap it in a list
                data_items = [data_items] if data_items else []
            
            # Filter out None or empty items
            data_items = [item for item in data_items if item and isinstance(item, dict)]

            logger.info(f"Extracted {len(data_items)} data items from {filename}")
            return data_items

        except (json.JSONDecodeError, ValueError) as e:
            error_msg = str(e)
            logger.error(f"Failed to parse AI response as JSON: {error_msg}")
            if response_text:
                logger.error(f"Response length: {len(response_text)}")
                logger.error(f"Response (first 2000 chars): {response_text[:2000]}")
                # Try to show where the error might be
                if isinstance(e, json.JSONDecodeError) and hasattr(e, 'pos'):
                    pos = e.pos
                    logger.error(f"JSON error position: {pos}")
                    if pos and pos < len(response_text):
                        start = max(0, pos - 200)
                        end = min(len(response_text), pos + 200)
                        logger.error(f"Context around error position:\n...{response_text[start:end]}...")
            raise ValueError(f"AI returned invalid JSON: {error_msg}")
        except Exception as e:
            message = str(e)
            logger.error(f"AI extraction failed: {message}")
            if "response_format" in message:
                raise ValueError(
                    "AI model rejected the requested response_format. "
                    "Verify that `AI_MODEL` supports the current `response_format` "
                    "and adjust `utils/ai_extractor.py` accordingly."
                ) from e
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
                error_type = type(e).__name__
                error_msg = str(e)
                logger.error(f"Extraction error (attempt {attempt + 1}/{max_retries}): {error_type}: {error_msg}")
                
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    logger.warning(f"Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Extraction failed after {max_retries} attempts: {error_type}: {error_msg}")
                    # Re-raise with more context if it's a JSON parsing error
                    if "json" in error_msg.lower() or "extra data" in error_msg.lower():
                        raise ValueError(
                            f"Failed to parse AI response as JSON: {error_msg}. "
                            f"Check server logs for full response details."
                        ) from e
                    raise

        return []  # Should never reach here

    def _parse_json_response(self, response_text: str) -> Dict[str, Any]:
        """
        Simple JSON parser - extract first complete JSON object and parse it.
        
        Since we use response_format with json_schema, OpenAI should return
        only valid JSON matching our schema. But if there's any extra content,
        we extract just the first complete JSON object.
        
        Args:
            response_text: Raw response text from AI
            
        Returns:
            Parsed JSON dictionary
            
        Raises:
            ValueError: If JSON cannot be parsed
        """
        if not response_text or not response_text.strip():
            raise ValueError("Empty response text")
        
        original_text = response_text
        response_text = response_text.strip()
        
        # Strategy 0: Remove markdown code blocks if present (sometimes OpenAI adds them)
        import re
        json_block_pattern = r'```(?:json)?\s*\n?(.*?)\n?```'
        match = re.search(json_block_pattern, response_text, re.DOTALL)
        if match:
            response_text = match.group(1).strip()
            logger.debug("Removed markdown code block wrapper")
        
        # Strategy 1: Try direct parse first (should work with response_format)
        try:
            result = json.loads(response_text)
            logger.debug("Successfully parsed JSON directly")
            return result
        except json.JSONDecodeError as e:
            error_msg = str(e).lower()
            logger.debug(f"Direct parse failed: {e}")
            
            # Strategy 2: If "extra data" error, use the error position
            if "extra data" in error_msg:
                if hasattr(e, 'pos') and e.pos is not None and e.pos > 0:
                    logger.debug(f"Got 'extra data' error at position {e.pos}, extracting up to that position")
                    try:
                        json_candidate = response_text[:e.pos].strip()
                        result = json.loads(json_candidate)
                        logger.info(f"Successfully parsed JSON by extracting up to position {e.pos}")
                        return result
                    except json.JSONDecodeError as e2:
                        logger.debug(f"Position-based extraction failed: {e2}")
                else:
                    logger.debug("'extra data' error but no position available")
            
            # Strategy 3: Extract first complete JSON object by finding matching braces
            logger.debug("Attempting to extract first complete JSON object via brace matching")
            first_brace = response_text.find('{')
            if first_brace == -1:
                raise ValueError(f"No JSON object found in response. Response starts with: {response_text[:100]}")
            
            # Find matching closing brace (handling strings and escapes)
            brace_count = 0
            in_string = False
            escape = False
            json_end = -1
            
            for i in range(first_brace, len(response_text)):
                char = response_text[i]
                
                if escape:
                    escape = False
                    continue
                
                if char == '\\':
                    escape = True
                    continue
                
                if char == '"' and not escape:
                    in_string = not in_string
                    continue
                
                if not in_string:
                    if char == '{':
                        brace_count += 1
                    elif char == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            json_end = i + 1
                            break
            
            if json_end == -1:
                raise ValueError(
                    f"Could not find complete JSON object (unmatched braces). "
                    f"Response length: {len(response_text)}, first 500 chars: {response_text[:500]}"
                )
            
            # Extract and parse the JSON object
            json_candidate = response_text[first_brace:json_end]
            try:
                result = json.loads(json_candidate)
                logger.info(f"Successfully parsed JSON after extracting {len(json_candidate)} chars via brace matching")
                return result
            except json.JSONDecodeError as e3:
                logger.error(f"Failed to parse extracted JSON: {e3}")
                logger.error(f"Extracted JSON (first 1000 chars): {json_candidate[:1000]}")
                logger.error(f"Extracted JSON (last 500 chars): {json_candidate[-500:]}")
                logger.error(f"Original response (first 1000 chars): {original_text[:1000]}")
                logger.error(f"Original response (last 500 chars): {original_text[-500:]}")
                raise ValueError(
                    f"Could not parse JSON from AI response. "
                    f"Error: {e3}. "
                    f"See server logs for full response details."
                )

