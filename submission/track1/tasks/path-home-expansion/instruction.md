# Expand home directories for opt-in path arguments

Add keyword-only expand_user=False to click.Path. This lets commands
expand quoted tilde paths that arrive literally from the shell or other inputs.

- If enabled, use os.path.expanduser before path resolution, existence and
  access checks, and output coercion. Validate normally when expansion
  leaves a path unchanged.
- Preserve path_type coercion and the '-' sentinel with allow_dash=True.
  Paths stay literal by default. Errors quote the original input.

Implement the feature in the Click checkout at /workspace. Preserve existing behavior outside the requested change. Use pytest to check your work.
