from __future__ import annotations

import time
import uuid

from twilio.rest import Client

from .artifacts import ArtifactStore
from .config import Settings
from .scenarios import Scenario


class TwilioCallRunner:
    def __init__(self, settings: Settings, store: ArtifactStore):
        self.settings = settings
        self.store = store
        self.client = Client(settings.twilio_account_sid, settings.twilio_auth_token)

    def start_call(self, run_id: str, scenario: Scenario) -> str:
        self.settings.assert_test_number_only()
        call_id = f"{scenario.id}-{uuid.uuid4().hex[:8]}"
        answer_url = f"{self.settings.public_base_url}/twilio/answer/{run_id}/{call_id}/{scenario.id}"
        status_url = f"{self.settings.public_base_url}/twilio/status/{run_id}/{call_id}"
        recording_url = f"{self.settings.public_base_url}/twilio/recording/{run_id}/{call_id}"
        call = self.client.calls.create(
            to=self.settings.target_phone_number,
            from_=self.settings.twilio_from_number,
            url=answer_url,
            method="POST",
            record=True,
            recording_channels="dual",
            time_limit=scenario.max_minutes * 60 + self.settings.call_time_limit_buffer_seconds,
            recording_status_callback=recording_url,
            recording_status_callback_method="POST",
            status_callback=status_url,
            status_callback_method="POST",
            status_callback_event=["initiated", "ringing", "answered", "completed"],
            timeout=30,
        )
        self.store.write_call_manifest(
            run_id,
            call_id,
            scenario,
            {
                "twilio_call_sid": call.sid,
                "target_phone_number": self.settings.target_phone_number,
                "from_number": self.settings.twilio_from_number,
                "answer_url": answer_url,
                "time_limit_seconds": scenario.max_minutes * 60 + self.settings.call_time_limit_buffer_seconds,
                "created_at": time.time(),
            },
        )
        return call_id
