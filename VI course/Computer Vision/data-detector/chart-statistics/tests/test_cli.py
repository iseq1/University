from chart_statistics.cli import build_parser

def test_cli_presentation_arg():
    args=build_parser().parse_args(["--presentation","a.pptx"])
    assert args.presentation=="a.pptx"
