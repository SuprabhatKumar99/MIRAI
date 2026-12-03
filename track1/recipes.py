"""Click feature recipes. Each declares a contract, source edits and behavior cases."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Edit:
    path: str
    before: str
    after: str
    mutation: tuple[str, str] | None = None


@dataclass(frozen=True)
class Feature:
    slug: str
    title: str
    requirements: str
    edits: tuple[Edit, ...]
    tests: str
    upstream_marker: str


CORE = "src/click/core.py"
TYPES = "src/click/types.py"
UTILS = "src/click/utils.py"
INIT = "src/click/__init__.py"

FEATURES = (
    Feature(
        "delimited-param-type", "Convert one delimited token to typed values",
        """Add the public Click parameter type click.Delimited(item_type, *, separator=",").
A CLI can use it to accept a list of IDs while consuming one argument token.

- Accept ordinary Click type specifications, such as int and click.Choice.
- Split text on the literal separator and strip surrounding item whitespace.
  Accept a list or tuple as a pre-split input, such as a programmatic default.
  Return a tuple with the inner type applied to each item, forwarding the
  current parameter and context.
- Raise BadParameter for empty items and unsupported input types. Raise
  ValueError on construction if the separator is empty. Keep nargs at one.""",
        (
            Edit(INIT, "from .types import DateTime as DateTime\n",
                 "from .types import DateTime as DateTime\nfrom .types import Delimited as Delimited\n"),
            Edit(TYPES, "\ndef _guess_type(\n", '''
class Delimited(ParamType[tuple[t.Any, ...]]):
    """Convert one delimited token or a pre-split default to typed items."""

    name = "delimited"

    def __init__(
        self, item_type: type[t.Any] | ParamType[t.Any], *, separator: str = ","
    ) -> None:
        if not separator:
            raise ValueError("separator must not be empty")
        self.item_type = convert_type(item_type)
        self.separator = separator

    def convert(
        self, value: t.Any, param: Parameter | None, ctx: Context | None
    ) -> tuple[t.Any, ...]:
        if isinstance(value, str):
            items = value.split(self.separator)
        elif isinstance(value, (list, tuple)):
            items = value
        else:
            self.fail(_("Expected text, a list, or a tuple."), param, ctx)

        converted = []
        for item in items:
            if isinstance(item, str):
                item = item.strip()
                if not item:
                    self.fail(_("Delimited items must not be empty."), param, ctx)
            converted.append(self.item_type(item, param, ctx))
        return tuple(converted)


def _guess_type(
''', ("value.split(self.separator)", 'value.split(",")')),
        ),
        '''
def test_one_token_with_custom_separator():
    @click.command()
    @click.option("--ids", type=click.Delimited(int, separator="::"))
    @click.argument("label")
    def cli(ids, label):
        click.echo(f"{ids!r} {label}")

    result = CliRunner().invoke(cli, ["--ids", "1:: 2 ::3", "batch"])
    assert result.exit_code == 0, result.output
    assert result.output == "(1, 2, 3) batch\\n"


def test_pre_split_input_and_inner_type():
    typ = click.Delimited(click.Choice(["North", "South"], case_sensitive=False))
    assert typ.convert([" north ", "SOUTH"], None, None) == ("North", "South")
    assert typ.convert(("South",), None, None) == ("South",)
    assert typ.convert(" North , south ", None, None) == ("North", "South")


def test_invalid_items():
    typ = click.Delimited(int)
    for value in ("1,,2", "1, ", "1,nope", 123):
        with pytest.raises(click.BadParameter):
            typ.convert(value, None, None)
    with pytest.raises(ValueError):
        click.Delimited(int, separator="")
''', "class Delimited(",
    ),
    Feature(
        "group-registration-order", "List commands in workflow order",
        """Add keyword-only sort_commands=True to click.Group. The default is
alphabetical ordering. With False, list commands in registration order for
list_commands, help, shell completion, and Context.to_info_dict. Replacing
a command keeps its position. Hidden command visibility stays unchanged.

With sort_commands=False, a CommandCollection lists its direct registrations
first, then each source's own listing in source order. Deduplicate by first
occurrence. Retain alphabetical order by default and preserve dispatch
precedence in both modes.""",
        (
            Edit(CORE, "        result_callback: t.Callable[..., t.Any] | None = None,\n        **kwargs: t.Any,\n",
                 "        result_callback: t.Callable[..., t.Any] | None = None,\n        *,\n        sort_commands: bool = True,\n        **kwargs: t.Any,\n"),
            Edit(CORE, "        self.commands = commands\n",
                 "        self.commands = commands\n        self.sort_commands = sort_commands\n"),
            Edit(CORE, "        return sorted(self.commands)\n",
                 "        return sorted(self.commands) if self.sort_commands else list(self.commands)\n"),
            Edit(CORE, """        rv: set[str] = set(super().list_commands(ctx))

        for source in self.sources:
            rv.update(source.list_commands(ctx))

        return sorted(rv)
""", """        names = dict.fromkeys(super().list_commands(ctx))

        for source in self.sources:
            names.update(dict.fromkeys(source.list_commands(ctx)))

        return sorted(names) if self.sort_commands else list(names)
""", ("return sorted(names) if self.sort_commands else list(names)", "return sorted(names)")),
        ),
        '''
def test_help_completion_and_introspection():
    cli = click.Group("cli", sort_commands=False)
    cli.add_command(click.Command("stage"))
    cli.add_command(click.Command("apply"))
    cli.add_command(click.Command("internal", hidden=True))
    cli.add_command(click.Command("stage", help="Replacement"))
    ctx = click.Context(cli)
    assert cli.list_commands(ctx) == ["stage", "apply", "internal"]
    assert list(ctx.to_info_dict()["command"]["commands"]) == ["stage", "apply", "internal"]
    assert [item.value for item in cli.shell_complete(ctx, "")] == ["stage", "apply"]
    output = CliRunner().invoke(cli, ["--help"]).output
    assert output.index("stage") < output.index("apply")
    assert "internal" not in output
    assert "Replacement" in output


def test_collection_order_and_precedence():
    source = click.Group("source", commands=[click.Command("zebra"), click.Command("build")],
                         sort_commands=False)
    other = click.Group("other", commands=[click.Command("deploy"), click.Command("audit")])
    direct = click.Command("build", callback=lambda: click.echo("direct"))
    cli = click.CommandCollection("cli", sources=[source, other], commands=[direct],
                                  sort_commands=False)
    assert cli.list_commands(click.Context(cli)) == ["build", "zebra", "audit", "deploy"]
    assert CliRunner().invoke(cli, ["build"]).output == "direct\\n"


def test_alphabetic_order_remains_default():
    for settings in ({}, {"sort_commands": True}):
        cli = click.Group("cli", commands=[click.Command("z"), click.Command("a")], **settings)
        assert cli.list_commands(click.Context(cli)) == ["a", "z"]
''', "sort_commands",
    ),
    Feature(
        "inherited-parameter-source", "Look up parameter sources in enclosing commands",
        """Nested subcommands may need to know how the user configured the parent CLI.
Add keyword-only inherit=False to Context.get_parameter_source(name).
When enabled, search this context and then each parent, nearest first.
Return the first recorded ParameterSource or None when no record exists.
A child's recorded default shadows a parent's explicit value. Preserve
local-only lookup by default and leave parameter values and records intact.""",
        (
            Edit(CORE, "    def get_parameter_source(self, name: str) -> ParameterSource | None:\n",
                 "    def get_parameter_source(\n        self, name: str, *, inherit: bool = False\n    ) -> ParameterSource | None:\n"),
            Edit(CORE, "        :param name: The name of the parameter.\n        :rtype: ParameterSource\n",
                 "        :param name: The name of the parameter.\n        :param inherit: Look in parent contexts when absent locally.\n        :rtype: ParameterSource\n"),
            Edit(CORE, "        return self._parameter_source.get(name)\n",
                 """        ctx: Context | None = self
        while ctx is not None:
            source = ctx._parameter_source.get(name)
            if source is not None or not inherit:
                return source
            ctx = ctx.parent
        return None
""", ("ctx = ctx.parent\n        return None", "ctx = None\n        return None")),
        ),
        '''
def test_nested_command_reads_root_environment_source():
    @click.group()
    @click.option("--profile", envvar="TRACK1_PROFILE")
    def cli(profile):
        pass

    @cli.group()
    def server():
        pass

    @server.command()
    @click.pass_context
    def start(ctx):
        assert ctx.get_parameter_source("profile") is None
        assert "profile" not in ctx.params
        click.echo(ctx.get_parameter_source("profile", inherit=True).name)

    result = CliRunner().invoke(cli, ["server", "start"], env={"TRACK1_PROFILE": "dev"})
    assert result.exit_code == 0, result.exception
    assert result.output == "ENVIRONMENT\\n"


def test_nearest_source_wins_including_defaults():
    cmd = click.Command("test")
    root = click.Context(cmd)
    middle = click.Context(cmd, parent=root)
    leaf = click.Context(cmd, parent=middle)
    root.set_parameter_source("profile", click.ParameterSource.COMMANDLINE)
    middle.set_parameter_source("profile", click.ParameterSource.DEFAULT)
    assert leaf.get_parameter_source("profile", inherit=True) is click.ParameterSource.DEFAULT
    leaf.set_parameter_source("profile", click.ParameterSource.PROMPT)
    assert leaf.get_parameter_source("profile", inherit=True) is click.ParameterSource.PROMPT


def test_absent_sources_and_explicit_opt_out():
    cmd = click.Command("test")
    root = click.Context(cmd)
    leaf = click.Context(cmd, parent=root)
    root.set_parameter_source("mode", click.ParameterSource.DEFAULT_MAP)
    assert leaf.get_parameter_source("mode", inherit=False) is None
    assert leaf.get_parameter_source("missing", inherit=True) is None
    assert root.get_parameter_source("missing", inherit=True) is None
''', " inherit: bool = False",
    ),
    Feature(
        "echo-output-terminator", "Write a custom output terminator",
        """Streaming CLIs may want to end a progress update with carriage return
or delimit binary records with a NUL. Add keyword-only end to click.echo.

- With end=None, retain existing nl behavior. An explicit end replaces the
  newline even when nl=False. An empty terminator writes no suffix.
- Text requires a str terminator and bytes or bytearray requires bytes.
  Reject mismatches with TypeError before writing. Treat a None message as
  empty text and leave caller-owned bytearrays intact.
- Preserve stream selection, ANSI stripping for text, and flushing.""",
        (
            Edit(UTILS, "    color: bool | None = None,\n) -> None:\n    \"\"\"Print a message",
                 "    color: bool | None = None,\n    *,\n    end: str | bytes | None = None,\n) -> None:\n    \"\"\"Print a message"),
            Edit(UTILS, "    :param nl: Print a newline after the message. Enabled by default.\n",
                 "    :param nl: Print a newline after the message. Enabled by default.\n    :param end: Explicit text or binary terminator, overriding nl.\n"),
            Edit(UTILS, '''    if nl:
        if isinstance(out, str):
            out += "\\n"
        else:
            out += b"\\n"
''', '''    if isinstance(out, str):
        if end is not None and not isinstance(end, str):
            raise TypeError("text messages require a str terminator")
        out += end if end is not None else "\\n" if nl else ""
    else:
        if end is not None and not isinstance(end, bytes):
            raise TypeError("binary messages require a bytes terminator")
        out = out + (end if end is not None else b"\\n" if nl else b"")
''', ('out += end if end is not None else "\\n" if nl else ""',
      'out += (end if end is not None else "\\n") if nl else ""')),
        ),
        '''
def test_text_terminator_overrides_nl_and_strips_styles():
    from io import StringIO

    stream = StringIO()
    click.echo(click.style("progress", fg="red"), end="\\r", nl=False, color=False, file=stream)
    click.echo("done", end="", file=stream)
    click.echo(None, end="!", file=stream)
    assert stream.getvalue() == "progress\\rdone!"


def test_binary_terminator_preserves_message():
    from io import BytesIO

    stream = BytesIO()
    message = bytearray(b"record")
    click.echo(message, end=b"\\0", file=stream)
    click.echo(b"next", end=None, file=stream, nl=False)
    assert stream.getvalue() == b"record\\0next"
    assert message == bytearray(b"record")


def test_mismatches_write_nothing():
    from io import BytesIO, StringIO

    text = StringIO()
    binary = BytesIO()
    click.echo(None, end="", file=text)
    for message, end, stream in [("text", b"!", text), (b"bytes", "!", binary)]:
        with pytest.raises(TypeError):
            click.echo(message, end=end, file=stream)
        assert not stream.getvalue()
''', "    end: str | bytes | None",
    ),
    Feature(
        "path-home-expansion", "Expand home directories for opt-in path arguments",
        """Add keyword-only expand_user=False to click.Path. This lets commands
expand quoted tilde paths that arrive literally from the shell or other inputs.

- If enabled, use os.path.expanduser before path resolution, existence and
  access checks, and output coercion. Validate normally when expansion
  leaves a path unchanged.
- Preserve path_type coercion and the '-' sentinel with allow_dash=True.
  Paths stay literal by default. Errors quote the original input.""",
        (
            Edit(TYPES, "        executable: bool = False,\n    ) -> None:\n        self.exists = exists\n",
                 "        executable: bool = False,\n        *,\n        expand_user: bool = False,\n    ) -> None:\n        self.exists = exists\n        self.expand_user = expand_user\n"),
            Edit(TYPES, "        if not is_dash:\n            if self.resolve_path:\n",
                 "        if not is_dash:\n            if self.expand_user:\n                rv = os.path.expanduser(rv)\n            if self.resolve_path:\n",
                 ("rv = os.path.expanduser(rv)",
                  "rv = rv if isinstance(rv, bytes) else os.path.expanduser(rv)")),
            Edit(TYPES, "            if self.executable and not os.access(value, os.X_OK):\n",
                 "            executable_path = rv if self.expand_user else value\n            if self.executable and not os.access(executable_path, os.X_OK):\n"),
        ),
        '''
def test_expand_before_validation_and_report_original_input(monkeypatch, tmp_path):
    from pathlib import Path

    config = tmp_path / "config.ini"
    config.touch()
    monkeypatch.setenv("HOME", str(tmp_path))

    @click.command()
    @click.argument("config", type=click.Path(exists=True, dir_okay=False, resolve_path=True,
                                              expand_user=True, path_type=Path))
    def cli(config):
        assert isinstance(config, Path)
        click.echo(config)

    result = CliRunner().invoke(cli, ["~/config.ini"])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == str(config.resolve())
    missing = CliRunner().invoke(cli, ["~/missing"])
    assert missing.exit_code == 2
    assert "~/missing" in missing.output


def test_literal_mode_dash_and_bytes(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert click.Path(expand_user=False).convert("~/new", None, None) == "~/new"
    assert click.Path(expand_user=True, exists=True, allow_dash=True).convert("-", None, None) == "-"
    assert click.Path(expand_user=True, path_type=bytes).convert(b"~/new", None, None) == bytes(tmp_path / "new")


def test_expanded_executable_is_checked(monkeypatch, tmp_path):
    import os

    monkeypatch.setenv("HOME", str(tmp_path))
    target = tmp_path / "tool"
    target.touch()
    real_access = os.access
    monkeypatch.setattr(os, "access", lambda path, mode: path == str(target)
                        if mode == os.X_OK else real_access(path, mode))
    assert click.Path(expand_user=True, executable=True).convert("~/tool", None, None) == str(target)
''', "        expand_user: bool = False",
    ),
)
