# List commands in workflow order

Add keyword-only sort_commands=True to click.Group. The default is
alphabetical ordering. With False, list commands in registration order for
list_commands, help, shell completion, and Context.to_info_dict. Replacing
a command keeps its position. Hidden command visibility stays unchanged.

With sort_commands=False, a CommandCollection lists its direct registrations
first, then each source's own listing in source order. Deduplicate by first
occurrence. Retain alphabetical order by default and preserve dispatch
precedence in both modes.

Implement the feature in the Click checkout at /workspace. Preserve existing behavior outside the requested change. Use pytest to check your work.
