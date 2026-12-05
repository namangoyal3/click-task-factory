# Add command aliases to `click.Group`

Allow commands in a group to be invoked by alternative names.

API:
- `Group.command(..., aliases=[...])` and `Group.group(..., aliases=[...])` accept an `aliases` keyword (a list of strings). It is consumed by the group and is not passed to the command class.
- `Group.add_alias(alias, name)` registers `alias` for the already-registered command `name`. It raises `KeyError` if `name` is not registered and `ValueError` if `alias` is already a command name or an alias.
- `Group.aliases` is a `dict[str, str]` mapping alias -> canonical command name (empty by default).

Behavior:
- `Group.get_command(ctx, alias)` returns the aliased command. Invoking `cli ls` runs the command registered as `list`.
- `Group.list_commands` returns canonical names only, so aliases do not appear in the `Commands:` section of `--help`.
- In the help output, a command that has aliases shows them after its name in the `Commands:` listing, formatted `list (ls)`; with several aliases `list (ls, l)`, in registration order. Commands with no aliases are unchanged.
- The context's `info_name` for an aliased invocation is the canonical command name (`list`), not the alias.
