"""Email integration — swap the backend without touching callers."""

import structlog

from src.config.settings import settings

log = structlog.get_logger()


class EmailService:
    """Send transactional emails.

    When EMAILS_ENABLED=false (default in dev), calls are no-ops so the
    rest of the app works without SMTP credentials.
    """

    async def send(
        self,
        *,
        to: str,
        subject: str,
        html_body: str,
        text_body: str = "",
    ) -> bool:
        """Send an email to a single recipient.

        Args:
            to: Recipient email address.
            subject: Email subject line.
            html_body: HTML email body.
            text_body: Plain-text fallback (optional).

        Returns:
            True if sent, False if emails are disabled.
        """
        if not settings.EMAILS_ENABLED:
            log.debug("email_skipped", to=to, subject=subject)
            return False

        try:
            import smtplib
            from email.mime.multipart import MIMEMultipart
            from email.mime.text import MIMEText

            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{settings.EMAILS_FROM_NAME} <{settings.EMAILS_FROM_ADDRESS}>"
            msg["To"] = to
            if text_body:
                msg.attach(MIMEText(text_body, "plain"))
            msg.attach(MIMEText(html_body, "html"))

            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                server.starttls()
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.sendmail(settings.EMAILS_FROM_ADDRESS, to, msg.as_string())

            log.info("email_sent", to=to, subject=subject)
            return True
        except Exception:
            log.exception("email_failed", to=to, subject=subject)
            return False

    async def send_welcome(self, *, to: str, full_name: str | None = None) -> bool:
        name = full_name or "there"
        return await self.send(
            to=to,
            subject="Welcome to Startitup!",
            html_body=f"<p>Hi {name}, welcome aboard!</p>",
            text_body=f"Hi {name}, welcome aboard!",
        )

    async def send_password_reset(self, *, to: str, reset_link: str) -> bool:
        return await self.send(
            to=to,
            subject="Reset your password",
            html_body=f'<p>Click <a href="{reset_link}">here</a> to reset your password.</p>',
            text_body=f"Reset your password: {reset_link}",
        )


email_service = EmailService()
