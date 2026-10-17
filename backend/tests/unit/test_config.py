from clarivo.core.config import Settings


def test_learning_policy_defaults() -> None:
    settings = Settings(_env_file=None)

    assert settings.transcript_future_context_seconds == 300
    assert settings.auto_save_doubts is True

