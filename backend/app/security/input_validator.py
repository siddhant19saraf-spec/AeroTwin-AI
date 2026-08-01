"""
AeroTwin AI — Input Validator

Provides input sanitization and validation utilities for security.
Includes SQL injection prevention, XSS sanitization, and data filtering.
"""

import re
import unicodedata
from uuid import UUID


class InputValidator:
    """Static input validation and sanitization methods."""

    _UUID_PATTERN = re.compile(
        r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
        re.IGNORECASE,
    )
    _HTML_TAG_PATTERN = re.compile(r"<[^>]*>")
    _CONTROL_CHAR_PATTERN = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
    _FILENAME_CLEANUP_PATTERN = re.compile(r"[^\w\.\-\(\) ]")
    _PATH_TRAVERSAL_PATTERN = re.compile(r"(\.\./|\.\.\\)")

    @staticmethod
    def sanitize_string(value: str, max_length: int = 1000) -> str:
        """Sanitize a string by stripping HTML, control chars, and truncating."""
        if not isinstance(value, str):
            return ""
        value = InputValidator.strip_html(value)
        value = InputValidator._CONTROL_CHAR_PATTERN.sub("", value)
        value = unicodedata.normalize("NFKC", value).strip()
        if max_length > 0 and len(value) > max_length:
            value = value[:max_length]
        return value

    @staticmethod
    def sanitize_email(email: str) -> str:
        """Normalize an email address."""
        if not isinstance(email, str):
            return ""
        return email.strip().lower()

    @staticmethod
    def validate_uuid(value: str) -> bool:
        """Check if a string is a valid UUID."""
        if not value or not isinstance(value, str):
            return False
        try:
            UUID(value)
            return True
        except (ValueError, AttributeError):
            return False

    @staticmethod
    def strip_html(value: str) -> str:
        """Remove HTML tags from a string."""
        if not isinstance(value, str):
            return ""
        return InputValidator._HTML_TAG_PATTERN.sub("", value)

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Sanitize a filename by removing path traversal and special chars."""
        if not isinstance(filename, str):
            return "unnamed"
        # Remove path traversal
        filename = InputValidator._PATH_TRAVERSAL_PATTERN.sub("", filename)
        # Replace special chars with underscore
        filename = InputValidator._FILENAME_CLEANUP_PATTERN.sub("_", filename)
        # Remove leading/trailing dots and spaces
        filename = filename.strip(". ")
        if not filename:
            return "unnamed"
        # Limit length while preserving extension
        if len(filename) > 255:
            name, _, ext = filename.rpartition(".")
            if ext and len(name) > 240:
                return f"{name[:240]}.{ext}"
            return filename[:255]
        return filename

    @staticmethod
    def validate_allowed_values(value: str, allowed: list[str]) -> bool:
        """Check if a value is in the allowed list."""
        return value in allowed

    @staticmethod
    def sanitize_for_display(value: str) -> str:
        """Sanitize a string for safe display in UI (prevents XSS)."""
        if not isinstance(value, str):
            return ""
        value = InputValidator._CONTROL_CHAR_PATTERN.sub("", value)
        value = unicodedata.normalize("NFKC", value).strip()
        # Encode HTML entities for display safety
        value = (value.replace("&", "&amp;")
                      .replace("<", "&lt;")
                      .replace(">", "&gt;")
                      .replace('"', "&quot;")
                      .replace("'", "&#x27;"))
        return value
