"""Loops (loops.so) transactional email provider.

API reference (verified against loops.so/docs/api-reference/send-transactional-email):
- POST /v1/transactional  {email, transactionalId, addToAudience, dataVariables, attachments}
  Bearer API key; responds {"success": true, "emailId": ...} once the email is queued.

Loops renders emails from templates built in its dashboard, so this provider sends
``EmailTemplateData`` variables instead of our HTML. Subject is a data variable too:
set the template's Subject field to the ``subject`` variable.
"""

import base64
import logging
from collections.abc import Sequence
from typing import Any

import httpx

from app.core.config import settings
from app.domains.email.providers import EmailAttachment, EmailDeliveryError, EmailProvider
from app.domains.email.templates import GENERIC_TEMPLATE, EmailTemplateData

logger = logging.getLogger(__name__)


class LoopsEmailProvider(EmailProvider):
    # Tests replace this with an httpx.MockTransport.
    transport: httpx.BaseTransport | None = None

    def send(
        self,
        *,
        recipient: str,
        subject: str,
        text: str,
        html: str | None = None,
        attachments: Sequence[EmailAttachment] = (),
        template: EmailTemplateData | None = None,
    ) -> None:
        if not settings.loops_api_key:
            raise EmailDeliveryError("LOOPS_API_KEY is not configured.")
        key = template.key if template else GENERIC_TEMPLATE
        transactional_id = self.transactional_id(key)
        variables = dict(template.variables) if template else {"subject": subject, "text": text}
        payload: dict[str, Any] = {
            "email": recipient,
            "transactionalId": transactional_id,
            "addToAudience": settings.loops_add_to_audience,
            "dataVariables": variables,
        }
        if attachments:
            if settings.loops_attachments_enabled:
                payload["attachments"] = [
                    {
                        "filename": attachment.filename,
                        "contentType": attachment.mime_type,
                        "data": base64.b64encode(attachment.content).decode("ascii"),
                    }
                    for attachment in attachments
                ]
            else:
                # Loops rejects attachments until support enables them on the account.
                logger.warning(
                    "loops attachments disabled; sending without them",
                    extra={"provider": "loops", "template": key, "attachments": [a.filename for a in attachments]},
                )

        try:
            with httpx.Client(transport=self.transport, timeout=settings.loops_timeout_seconds) as client:
                response = client.post(
                    f"{settings.loops_api_url.rstrip('/')}/transactional",
                    json=payload,
                    headers={"Authorization": f"Bearer {settings.loops_api_key}"},
                )
        except httpx.HTTPError as exc:
            # Recipient address is PII; log the template and subject only.
            logger.exception("email send failed", extra={"provider": "loops", "template": key, "subject": subject})
            raise EmailDeliveryError("Could not reach Loops.") from exc

        body = _json(response)
        if response.is_error or body.get("success") is not True:
            message = str(body.get("message") or response.reason_phrase)
            logger.error(
                "email send failed",
                extra={"provider": "loops", "template": key, "subject": subject, "status_code": response.status_code, "error": message},
            )
            raise EmailDeliveryError(f"Loops rejected the email ({response.status_code}): {message}")
        logger.info("email sent", extra={"provider": "loops", "template": key, "subject": subject, "email_id": body.get("emailId")})

    @staticmethod
    def transactional_id(key: str) -> str:
        transactional_id = settings.loops_transactional_ids.get(key) or settings.loops_default_transactional_id
        if not transactional_id:
            raise EmailDeliveryError(f"No Loops transactional id for '{key}'; set LOOPS_DEFAULT_TRANSACTIONAL_ID.")
        return transactional_id


def _json(response: httpx.Response) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}
