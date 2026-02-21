from peersight import config, main


def test_show_config_lists_settings_without_key_values(monkeypatch):
    monkeypatch.setattr(config, "API_KEY", "sk-secret-value-123")
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", None)
    text = main.show_config()
    assert "Provider:" in text
    assert "OpenAI-compatible API key: set" in text
    assert "Anthropic API key: not set" in text
    assert "sk-secret-value-123" not in text


def test_quiet_flag_is_parsed():
    args = main.setup_arg_parser().parse_args(["paper.txt", "-q"])
    assert args.quiet is True
    args = main.setup_arg_parser().parse_args(["paper.txt"])
    assert args.quiet is False
