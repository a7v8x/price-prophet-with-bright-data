"""Desktop notifications for deal alerts (macOS only)."""

from __future__ import annotations

import logging
import platform
import subprocess

from .tracker import Deal

logger = logging.getLogger("dealhunter.notifications")


DEAL_EMOJI = {
    "price_drop": "📉",
    "target_hit": "🎯",
    "all_time_low": "🏆",
    "back_in_stock": "📦",
}


class NotificationManager:
    """Sends deal alerts as macOS desktop notifications."""

    def __init__(self, desktop: bool = True) -> None:
        self.desktop = desktop and platform.system() == "Darwin"
        self.sent_count = 0
        self.errors = 0

    def close(self) -> None:
        pass

    def notify(self, deal: Deal) -> dict[str, bool]:
        """Send a deal notification. Returns {channel: success}."""
        if not self.desktop:
            return {}

        ok = self._send_desktop(deal)
        if ok:
            self.sent_count += 1
        else:
            self.errors += 1
        return {"desktop": ok}

    def notify_batch(self, deals: list[Deal]) -> int:
        sent = 0
        for deal in deals:
            if any(self.notify(deal).values()):
                sent += 1
        return sent

    def _send_desktop(self, deal: Deal) -> bool:
        emoji = DEAL_EMOJI.get(deal.deal_type, "💰")
        title = f"{emoji} {deal.deal_type.replace('_', ' ').title()}"
        message = f"{deal.product_name}: ${deal.current_price:.2f} on {deal.store}"
        if deal.drop_pct:
            message += f" (-{deal.drop_pct:.1f}%)"

        try:
            subprocess.run(
                [
                    "osascript", "-e",
                    f'display notification "{message}" with title "{title}" subtitle "Price Prophet"',
                ],
                capture_output=True,
                timeout=5,
            )
            logger.info("Desktop notification sent for %s", deal.product_name)
            return True
        except Exception as e:
            logger.error("Desktop notification failed: %s", e)
            return False

    def get_stats(self) -> dict:
        return {
            "channels": ["desktop"] if self.desktop else [],
            "sent_count": self.sent_count,
            "errors": self.errors,
        }
