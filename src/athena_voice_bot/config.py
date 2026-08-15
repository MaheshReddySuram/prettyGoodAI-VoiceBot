from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

from .constants import TARGET_TEST_NUMBER_E164


def normalize_e164(value: str) -> str:
    cleaned = "".join(ch for ch in value.strip() if ch.isdigit() or ch == "+")
    if cleaned.startswith("00"):
        cleaned = "+" + cleaned[2:]
    if cleaned.startswith("1") and not cleaned.startswith("+"):
        cleaned = "+" + cleaned
    if cleaned.startswith("+1") and len(cleaned) == 12:
        return cleaned
    if cleaned.startswith("+"):
        return cleaned
    if len(cleaned) == 10:
        return "+1" + cleaned
    return cleaned


@dataclass(frozen=True)
class Settings:
    openai_api_key: str
    twilio_account_sid: str
    twilio_auth_token: str
    twilio_from_number: str
    public_base_url: str
    ws_base_url: str
    target_phone_number: str
    app_host: str
    app_port: int
    artifact_dir: Path
    realtime_model: str
    realtime_voice: str
    transcription_model: str
    analysis_model: str
    realtime_protocol: str
    patient_speak_first_after_seconds: float
    call_time_limit_buffer_seconds: int

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        target = normalize_e164(os.getenv("TARGET_PHONE_NUMBER", TARGET_TEST_NUMBER_E164))
        public_base_url = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
        ws_base_url = os.getenv("WS_BASE_URL", "").rstrip("/")
        if not ws_base_url and public_base_url:
            ws_base_url = public_base_url.replace("https://", "wss://").replace("http://", "ws://", 1)

        return cls(
            openai_api_key=os.getenv("OPENAI_API_KEY", ""),
            twilio_account_sid=os.getenv("TWILIO_ACCOUNT_SID", ""),
            twilio_auth_token=os.getenv("TWILIO_AUTH_TOKEN", ""),
            twilio_from_number=normalize_e164(os.getenv("TWILIO_FROM_NUMBER", "")),
            public_base_url=public_base_url,
            ws_base_url=ws_base_url,
            target_phone_number=target,
            app_host=os.getenv("APP_HOST", "0.0.0.0"),
            app_port=int(os.getenv("APP_PORT", "8000")),
            artifact_dir=Path(os.getenv("ARTIFACT_DIR", "artifacts")),
            realtime_model=os.getenv("OPENAI_REALTIME_MODEL", "gpt-realtime"),
            realtime_voice=os.getenv("OPENAI_REALTIME_VOICE", "marin"),
            transcription_model=os.getenv("OPENAI_TRANSCRIPTION_MODEL", "gpt-4o-mini-transcribe"),
            analysis_model=os.getenv("OPENAI_ANALYSIS_MODEL", "gpt-5-mini"),
            realtime_protocol=os.getenv("OPENAI_REALTIME_PROTOCOL", "ga").lower(),
            patient_speak_first_after_seconds=float(os.getenv("PATIENT_SPEAK_FIRST_AFTER_SECONDS", "4")),
            call_time_limit_buffer_seconds=int(os.getenv("CALL_TIME_LIMIT_BUFFER_SECONDS", "20")),
        )

    def validate_for_live_calls(self) -> None:
        missing = []
        for name, value in [
            ("OPENAI_API_KEY", self.openai_api_key),
            ("TWILIO_ACCOUNT_SID", self.twilio_account_sid),
            ("TWILIO_AUTH_TOKEN", self.twilio_auth_token),
            ("TWILIO_FROM_NUMBER", self.twilio_from_number),
            ("PUBLIC_BASE_URL", self.public_base_url),
            ("WS_BASE_URL", self.ws_base_url),
        ]:
            if not value:
                missing.append(name)
        if missing:
            raise ValueError("Missing required environment variables: " + ", ".join(missing))
        self.assert_test_number_only()

    def validate_for_collection(self) -> None:
        missing = []
        for name, value in [
            ("OPENAI_API_KEY", self.openai_api_key),
            ("TWILIO_ACCOUNT_SID", self.twilio_account_sid),
            ("TWILIO_AUTH_TOKEN", self.twilio_auth_token),
        ]:
            if not value:
                missing.append(name)
        if missing:
            raise ValueError("Missing required environment variables: " + ", ".join(missing))

    def assert_test_number_only(self) -> None:
        if normalize_e164(self.target_phone_number) != TARGET_TEST_NUMBER_E164:
            raise ValueError(
                f"Refusing to call {self.target_phone_number}. "
                f"This challenge bot is hard-guarded to {TARGET_TEST_NUMBER_E164}."
            )
