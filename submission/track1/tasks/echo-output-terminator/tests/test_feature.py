import click
from click.testing import CliRunner
import pytest

def test_text_terminator_overrides_nl_and_strips_styles():
    from io import StringIO

    stream = StringIO()
    click.echo(click.style("progress", fg="red"), end="\r", nl=False, color=False, file=stream)
    click.echo("done", end="", file=stream)
    click.echo(None, end="!", file=stream)
    assert stream.getvalue() == "progress\rdone!"


def test_binary_terminator_preserves_message():
    from io import BytesIO

    stream = BytesIO()
    message = bytearray(b"record")
    click.echo(message, end=b"\0", file=stream)
    click.echo(b"next", end=None, file=stream, nl=False)
    assert stream.getvalue() == b"record\0next"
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
