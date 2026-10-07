# Scripts Shared Library

This directory contains optional shared utilities for the MCP scripts.

## Purpose

The shared library provides common functionality that can be used across multiple scripts to reduce code duplication. However, **all scripts are designed to be fully self-contained** and do not require this library to function.

## Design Philosophy

1. **Optional Dependency**: Scripts work without the shared library
2. **Copy-Paste Friendly**: Each function is self-contained and can be copied into scripts
3. **Minimal Dependencies**: Only uses standard library and `requests`
4. **MCP Ready**: Functions are designed to be easily wrapped as MCP tools

## Modules

### `io.py` - I/O Utilities

Common file and configuration operations:

```python
from scripts.lib.io import load_json_config, save_json_output, merge_configs

# Load configuration
config = load_json_config("configs/uniprot_config.json")

# Merge with CLI overrides
merged_config = merge_configs(default_config, config, {"timeout": 60})

# Save output with metadata
save_json_output(result_data, "output.json")
```

**Functions:**
- `load_json_config()` - Load JSON configuration files
- `save_json_output()` - Save data to JSON with formatting
- `merge_configs()` - Merge configuration dictionaries
- `print_progress()` - Print progress messages with status icons
- `format_file_size()` - Human-readable file sizes
- `validate_file_exists()` - File existence validation
- `create_output_metadata()` - Standard output metadata

### `api_utils.py` - API Utilities

Common HTTP and API patterns:

```python
from scripts.lib.api_utils import make_api_request, RateLimiter

# Rate-limited API calls
rate_limiter = RateLimiter(calls_per_second=5)

# Make API request with error handling
rate_limiter.wait()
result = make_api_request(
    url="https://api.example.com/data",
    params={"query": "TP53"},
    timeout=30
)
```

**Functions:**
- `make_api_request()` - Standardized HTTP requests
- `safe_api_call_with_retry()` - Retry logic for API calls
- `build_query_params()` - Build and filter query parameters
- `format_api_url()` - Build URLs from components
- `extract_api_error_message()` - Extract error messages from responses
- `validate_api_response()` - Validate response structure
- `RateLimiter` - Simple rate limiting class

## Relationship to the Runtime Scripts

None of the runtime scripts import this library. That is intentional: the
scripts are shipped as self-contained files (they can be copied out and run
alone), so each one carries an inlined copy of the retry helper instead —
`_get_with_retry()` in every `scripts/*.py`.

The canonical retry policy lives here (`safe_api_call_with_retry()`):
connection errors, HTTP 429 and HTTP 5xx are retried twice with a 1s delay
and a 1.5x backoff; other responses are passed straight back to the caller.
If you change one, change the other so they do not drift.

## Usage Patterns

### In Self-Contained Scripts

Since all functions are self-contained, you can copy them directly into scripts:

```python
# Copy the function you need directly into your script
def load_json_config(config_path):
    """Load JSON configuration file."""
    # ... (function implementation)
```

### As Optional Import

Use the library when available, fall back to inline implementation:

```python
try:
    from scripts.lib.io import load_json_config
except ImportError:
    # Inline fallback implementation
    def load_json_config(config_path):
        import json
        with open(config_path) as f:
            return json.load(f)
```

### With MCP Tool Wrapping

The library functions are designed to be easily wrapped as MCP tools:

```python
@mcp.tool()
def load_config(config_path: str) -> dict:
    """Load JSON configuration for MCP tools."""
    return load_json_config(config_path)
```

## Testing

Test the shared library functions:

```bash
# Test I/O utilities
python -c "
from scripts.lib.io import merge_configs
result = merge_configs({'a': 1}, {'b': 2}, {'c': 3})
print(result)  # {'a': 1, 'b': 2, 'c': 3}
"

# Test API utilities  
python -c "
from scripts.lib.api_utils import format_api_url
url = format_api_url('https://api.com', 'v1', 'users', '123')
print(url)  # https://api.com/v1/users/123
"
```

## Best Practices

1. **Keep Functions Pure**: No side effects, clear inputs/outputs
2. **Handle Errors Gracefully**: Return error dictionaries rather than raising exceptions
3. **Document Parameters**: Clear docstrings with type hints
4. **Minimize Dependencies**: Only use standard library plus `requests`
5. **Stay Self-Contained**: Each function should work independently

## Migration Strategy

If you need to remove the shared library dependency:

1. **Identify Used Functions**: Check which functions your script uses
2. **Copy Function Code**: Copy the function implementation into your script
3. **Remove Import**: Remove the library import
4. **Test**: Verify the script still works independently

Example migration:

```python
# Before (using library)
from scripts.lib.io import save_json_output

def main():
    result = {"data": "value"}
    save_json_output(result, "output.json")

# After (self-contained)
import json
from pathlib import Path

def save_json_output(data, output_path, indent=2):
    """Save data to JSON file."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w') as f:
        json.dump(data, f, indent=indent)

def main():
    result = {"data": "value"}
    save_json_output(result, "output.json")
```

## Relationship to MCP Tools

This shared library is designed to support the transition from standalone scripts to MCP tools in Step 6. The functions provide common patterns that will be useful when wrapping scripts as MCP tools, while maintaining the self-contained nature required for reliable MCP tool implementation.