# Write a custom output terminator

Streaming CLIs may want to end a progress update with carriage return
or delimit binary records with a NUL. Add keyword-only end to click.echo.

- With end=None, retain existing nl behavior. An explicit end replaces the
  newline even when nl=False. An empty terminator writes no suffix.
- Text requires a str terminator and bytes or bytearray requires bytes.
  Reject mismatches with TypeError before writing. Treat a None message as
  empty text and leave caller-owned bytearrays intact.
- Preserve stream selection, ANSI stripping for text, and flushing.

Implement the feature in the Click checkout at /workspace. Preserve existing behavior outside the requested change. Use pytest to check your work.
