"""
Shared I/O utilities for MCP scripts.

These functions are extracted from common patterns across scripts to minimize duplication.
Each function is self-contained and can be copied into individual scripts if needed.
"""

import json
from pathlib import Path
from typing import Union, Any, Dict, Optional
import sys


def load_json_config(config_path: Union[str, Path]) -> Dict[str, Any]:
    """
    Load JSON configuration file.

    Args:
        config_path: Path to JSON config file

    Returns:
        Dict containing configuration data

    Raises:
        FileNotFoundError: If config file doesn't exist
        json.JSONDecodeError: If config file is invalid JSON
    """
    config_path = Path(config_path)

    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    try:
        with open(config_path, 'r') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        raise json.JSONDecodeError(f"Invalid JSON in config file {config_path}: {e}")


def save_json_output(
    data: Any,
    output_path: Union[str, Path],
    indent: int = 2,
    create_dirs: bool = True
) -> Path:
    """
    Save data to JSON file.

    Args:
        data: Data to save
        output_path: Path to save file
        indent: JSON indentation (default: 2)
        create_dirs: Create parent directories if needed

    Returns:
        Path object of saved file
    """
    output_path = Path(output_path)

    if create_dirs:
        output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w') as f:
        json.dump(data, f, indent=indent)

    return output_path


def merge_configs(
    default_config: Dict[str, Any],
    user_config: Optional[Dict[str, Any]] = None,
    cli_overrides: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Merge configuration dictionaries with precedence: CLI > user > default.

    Args:
        default_config: Default configuration
        user_config: User-provided configuration (optional)
        cli_overrides: CLI argument overrides (optional)

    Returns:
        Merged configuration dictionary
    """
    merged = default_config.copy()

    if user_config:
        merged.update(user_config)

    if cli_overrides:
        merged.update(cli_overrides)

    return merged


def print_progress(message: str, status: str = "info", file=None):
    """
    Print progress message to stderr with status indicator.

    Args:
        message: Message to print
        status: Status type ("info", "success", "error", "warning")
        file: File to print to (default: stderr)
    """
    if file is None:
        file = sys.stderr

    status_symbols = {
        "info": "ℹ️",
        "success": "✅",
        "error": "❌",
        "warning": "⚠️"
    }

    symbol = status_symbols.get(status, "•")
    print(f"{symbol} {message}", file=file)


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human readable format.

    Args:
        size_bytes: Size in bytes

    Returns:
        Formatted size string (e.g., "1.2 MB")
    """
    if size_bytes == 0:
        return "0 B"

    size_names = ["B", "KB", "MB", "GB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1

    return f"{size_bytes:.1f} {size_names[i]}"


def validate_file_exists(file_path: Union[str, Path], description: str = "File") -> Path:
    """
    Validate that a file exists.

    Args:
        file_path: Path to validate
        description: Description for error message

    Returns:
        Path object if file exists

    Raises:
        FileNotFoundError: If file doesn't exist
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"{description} not found: {file_path}")

    if not file_path.is_file():
        raise ValueError(f"{description} is not a regular file: {file_path}")

    return file_path


def create_output_metadata(
    input_params: Dict[str, Any],
    execution_info: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Create standard metadata for output files.

    Args:
        input_params: Input parameters used
        execution_info: Additional execution information

    Returns:
        Metadata dictionary
    """
    import datetime

    metadata = {
        "timestamp": datetime.datetime.now().isoformat(),
        "input_parameters": input_params,
        "version": "1.0.0"
    }

    if execution_info:
        metadata.update(execution_info)

    return metadata