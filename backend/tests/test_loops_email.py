import base64
import json
from collections.abc import Generator
from typing import Any

import httpx
import pytest

from app.core.config import Settings, settings
from app.domains.email import service as email_service
from app.domains.email.loops import LoopsEmailProvider
from app.domains.email.providers import EmailAttachment, EmailDeliveryError
from app.domains.email.templates import EmailContent, render_email


@pytest.fixture
def loops(monkeypatch: pytest.MonkeyPatch) -> Generator[list[httpx.Request], None, None]:
    monkeypatch.setattr(settings, "email_provider", "loops")
    monkeypatch.setattr(settings, "loops_api_key", "test-key")
    monkeypatch.setattr(settings, "loops_default_transactional_id", "generic-id")
    monkeypatch.setattr(settings, "loops_transactional_ids", {"auth.password_reset": "reset-id"})
    monkeypatch.setattr(settings, "loops_attachments_enabled", False)
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"success": True, "emailId": "email-1"})

    monkeypatch.setattr(LoopsEmailProvider, "transport", httpx.MockTransport(handler))
    yield requests


def _content(**overrides: Any) -> EmailContent:
    values: dict[str, Any] = {
        "subject": "Reset your threecal password",
        "heading": "Reset your password",
        "template": "auth.password_reset",
        "paragraphs": ["Hi Asha,", "Choose a new one here:"],
        "action": ("Choose a new password", "https://threecal.com/reset?token=abc"),
    }
    values.update(overrides)
    return EmailContent(**values)


def _send(content: EmailContent, attachments: list[EmailAttachment] | None = None) -> None:
    email_service.EmailService(email_service.get_email_provider()).send_rendered("asha@example.com", render_email(content), attachments or [])


def test_registry_selects_loops(loops: list[httpx.Request]) -> None:
    assert isinstance(email_service.get_email_provider(), LoopsEmailProvider)


def test_sends_mapped_template_with_variables(loops: list[httpx.Request]) -> None:
    _send(_content())

    request = loops[0]
    assert str(request.url) == "https://app.loops.so/api/v1/transactional"
    assert request.headers["Authorization"] == "Bearer test-key"
    body = json.loads(request.content)
    assert body["email"] == "asha@example.com"
    assert body["transactionalId"] == "reset-id"
    assert body["addToAudience"] is False
    variables = body["dataVariables"]
    assert variables["subject"] == "Reset your threecal password"
    assert variables["body"] == "Hi Asha,\n\nChoose a new one here:"
    assert variables["actionUrl"] == "https://threecal.com/reset?token=abc"
    # Every shared variable is present, even when empty.
    assert variables["details"] == "" and variables["links"] == ""
    assert "attachments" not in body


def test_unmapped_template_uses_default(loops: list[httpx.Request]) -> None:
    _send(_content(template="booking.reminder.host"))

    assert json.loads(loops[0].content)["transactionalId"] == "generic-id"


def test_attachments_dropped_unless_enabled(loops: list[httpx.Request], monkeypatch: pytest.MonkeyPatch) -> None:
    invite = EmailAttachment(filename="invite.ics", content=b"BEGIN:VCALENDAR", mime_type="text/calendar", params={"method": "REQUEST"})
    _send(_content(), [invite])
    assert "attachments" not in json.loads(loops[0].content)

    monkeypatch.setattr(settings, "loops_attachments_enabled", True)
    _send(_content(), [invite])
    attachment = json.loads(loops[1].content)["attachments"][0]
    assert attachment == {
        "filename": "invite.ics",
        "contentType": "text/calendar",
        "data": base64.b64encode(b"BEGIN:VCALENDAR").decode(),
    }


def test_rejection_raises(loops: list[httpx.Request], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        LoopsEmailProvider,
        "transport",
        httpx.MockTransport(lambda request: httpx.Response(400, json={"success": False, "message": "Missing required data variable(s): name"})),
    )
    with pytest.raises(EmailDeliveryError, match="Missing required data variable"):
        _send(_content())


def test_network_error_raises(loops: list[httpx.Request], monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=request)

    monkeypatch.setattr(LoopsEmailProvider, "transport", httpx.MockTransport(fail))
    with pytest.raises(EmailDeliveryError):
        _send(_content())


def test_missing_configuration_raises(loops: list[httpx.Request], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "loops_default_transactional_id", "")
    with pytest.raises(EmailDeliveryError, match="LOOPS_DEFAULT_TRANSACTIONAL_ID"):
        _send(_content(template="generic"))

    monkeypatch.setattr(settings, "loops_api_key", "")
    with pytest.raises(EmailDeliveryError, match="LOOPS_API_KEY"):
        _send(_content())
    assert loops == []


def test_transactional_ids_parsed_from_environment() -> None:
    parsed = Settings(loops_transactional_ids="auth.password_reset=abc, booking.confirmed.host=def")  # type: ignore[arg-type]
    assert parsed.loops_transactional_ids == {"auth.password_reset": "abc", "booking.confirmed.host": "def"}
    with pytest.raises(ValueError):
        Settings(loops_transactional_ids="no-separator")  # type: ignore[arg-type]
