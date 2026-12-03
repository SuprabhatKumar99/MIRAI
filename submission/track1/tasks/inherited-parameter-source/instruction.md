# Look up parameter sources in enclosing commands

Nested subcommands may need to know how the user configured the parent CLI.
Add keyword-only inherit=False to Context.get_parameter_source(name).
When enabled, search this context and then each parent, nearest first.
Return the first recorded ParameterSource or None when no record exists.
A child's recorded default shadows a parent's explicit value. Preserve
local-only lookup by default and leave parameter values and records intact.

Implement the feature in the Click checkout at /workspace. Preserve existing behavior outside the requested change. Use pytest to check your work.
