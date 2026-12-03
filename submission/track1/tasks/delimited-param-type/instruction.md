# Convert one delimited token to typed values

Add the public Click parameter type click.Delimited(item_type, *, separator=",").
A CLI can use it to accept a list of IDs while consuming one argument token.

- Accept ordinary Click type specifications, such as int and click.Choice.
- Split text on the literal separator and strip surrounding item whitespace.
  Accept a list or tuple as a pre-split input, such as a programmatic default.
  Return a tuple with the inner type applied to each item, forwarding the
  current parameter and context.
- Raise BadParameter for empty items and unsupported input types. Raise
  ValueError on construction if the separator is empty. Keep nargs at one.

Implement the feature in the Click checkout at /workspace. Preserve existing behavior outside the requested change. Use pytest to check your work.
