import pytest

from athena_voice_bot.config import Settings, normalize_e164
from athena_voice_bot.constants import TARGET_TEST_NUMBER_E164
from athena_voice_bot.scenarios import all_scenarios


def test_normalize_e164_us_numbers():
    assert normalize_e164("+1-805-439-8008") == TARGET_TEST_NUMBER_E164
    assert normalize_e164("8054398008") == TARGET_TEST_NUMBER_E164
    assert normalize_e164("18054398008") == TARGET_TEST_NUMBER_E164


def test_refuses_non_assessment_number(tmp_path):
    settings = Settings(
        openai_api_key="x",
        twilio_account_sid="x",
        twilio_auth_token="x",
        twilio_from_number="+15551234567",
        public_base_url="https://example.com",
        ws_base_url="wss://example.com",
        target_phone_number="+15550000000",
        app_host="127.0.0.1",
        app_port=8000,
        artifact_dir=tmp_path,
        realtime_model="gpt-realtime",
        realtime_voice="marin",
        transcription_model="gpt-4o-mini-transcribe",
        analysis_model="gpt-5-mini",
        realtime_protocol="ga",
        patient_speak_first_after_seconds=4,
        call_time_limit_buffer_seconds=20,
    )
    with pytest.raises(ValueError):
        settings.assert_test_number_only()


def test_has_more_than_minimum_scenario_variety():
    scenarios = all_scenarios()
    assert len(scenarios) >= 10
    ids = {scenario.id for scenario in scenarios}
    assert "refill_routine" in ids
    assert "barge_in" in ids
    assert "date_logic_weekend" in ids
