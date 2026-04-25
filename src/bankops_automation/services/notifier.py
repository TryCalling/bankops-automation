import logging

import httpx
from tenacity import Retrying, retry_if_exception_type, stop_after_attempt, wait_exponential

from bankops_automation.config import Settings
from bankops_automation.models import ProcessingSummary


class TelegramNotifier:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.logger = logging.getLogger(__name__)

    def send_processing_summary(self, summary: ProcessingSummary) -> None:
        if not self.settings.telegram_enabled:
            self.logger.info("telegram_alert_skipped")
            return

        message = self._build_message(summary)

        retrying = Retrying(
            stop=stop_after_attempt(self.settings.max_retry_attempts),
            wait=wait_exponential(multiplier=self.settings.retry_wait_seconds, min=1, max=10),
            retry=retry_if_exception_type(httpx.HTTPError),
            reraise=True,
        )

        for attempt in retrying:
            with attempt:
                with httpx.Client(timeout=self.settings.http_timeout) as client:
                    response = client.post(
                        f"https://api.telegram.org/bot{self.settings.telegram_bot_token}/sendMessage",
                        json={
                            "chat_id": self.settings.telegram_chat_id,
                            "text": message,
                        },
                    )
                    response.raise_for_status()

    def _build_message(self, summary: ProcessingSummary) -> str:
        return (
            f"bankops-automation\n"
            f"status: {summary.status}\n"
            f"file: {summary.source_file}\n"
            f"rows: {summary.row_count}\n"
            f"success: {summary.success_count}\n"
            f"failed: {summary.failed_count}\n"
            f"pending: {summary.pending_count}\n"
            f"total_amount: {summary.total_amount}\n"
            f"errors: {len(summary.errors)}"
        )

