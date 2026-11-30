
from datetime import datetime, timezone
import math


class ResourceScheduler:
    """
    Selects the most suitable peer based on CPU usage
    and available RAM.
    """

    def __init__(
        self,
        max_cpu_usage=80,
        min_available_ram_mb=256,
        max_report_age_seconds=30
    ):
        self.peer_resources = {}
        self.max_cpu_usage = max_cpu_usage
        self.min_available_ram_mb = min_available_ram_mb
        self.max_report_age_seconds = max_report_age_seconds

    def update_resource_report(self, report):
        """Validate and store a peer's latest resource report."""

        if not isinstance(report, dict):
            return False

        node_id = report.get("node_id")
        cpu_usage = report.get("cpu_usage")
        total_ram = report.get("total_ram")
        available_ram = report.get("available_ram")
        timestamp = report.get("timestamp")

        if not isinstance(node_id, str) or not node_id.strip():
            return False

        for value in (cpu_usage, total_ram, available_ram):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                return False

        if not 0 <= cpu_usage <= 100:
            return False

        if total_ram <= 0:
            return False

        if not 0 <= available_ram <= total_ram:
            return False

        if not isinstance(timestamp, str):
            return False

        try:
            report_time = datetime.fromisoformat(
                timestamp.replace("Z", "+00:00")
            )

            if report_time.tzinfo is None:
                return False

            report_time = report_time.astimezone(timezone.utc)

        except (ValueError, OverflowError):
            return False

        now = datetime.now(timezone.utc)
        age = (now - report_time).total_seconds()

        # Reject future-dated and stale reports.
        if age < 0 or age > self.max_report_age_seconds:
            return False

        # Reject duplicate or older reports.
        existing_report = self.peer_resources.get(node_id)

        if existing_report:
            try:
                existing_time = datetime.fromisoformat(
                    existing_report["timestamp"].replace("Z", "+00:00")
                ).astimezone(timezone.utc)
            except (ValueError, TypeError, KeyError):
                return False

            if report_time <= existing_time:
                return False

        self.peer_resources[node_id] = report.copy()
        return True

    def get_peer_resources(self):
        """Return all stored peer resource reports."""
        return {
            node_id: report.copy()
            for node_id, report in self.peer_resources.items()
        }

    def _is_report_fresh(self, report):
        """Check whether a resource report is recent."""
        try:
            report_time = datetime.fromisoformat(
                report["timestamp"].replace("Z", "+00:00")
            ).astimezone(timezone.utc)

            age = (
                datetime.now(timezone.utc) - report_time
            ).total_seconds()

            return 0 <= age <= self.max_report_age_seconds

        except (ValueError, TypeError, KeyError):
            return False

    def _calculate_score(self, report):
        """
        Lower score means a more suitable peer.
        CPU load contributes 60%.
        RAM usage contributes 40%.
        """
        cpu_score = report["cpu_usage"] * 0.60

        ram_usage_ratio = (
            1 - report["available_ram"] / report["total_ram"]
        )

        ram_score = ram_usage_ratio * 100 * 0.40

        return cpu_score + ram_score

    def rank_peers(self, exclude_node_ids=None):
        """Return eligible peers ranked from most to least suitable."""

        excluded = set(exclude_node_ids or [])
        eligible_peers = []

        for node_id, report in self.peer_resources.items():

            if node_id in excluded:
                continue

            if not self._is_report_fresh(report):
                continue

            if report["cpu_usage"] > self.max_cpu_usage:
                continue

            if report["available_ram"] < self.min_available_ram_mb:
                continue

            score = self._calculate_score(report)

            eligible_peers.append({
                "node_id": node_id,
                "cpu_usage": report["cpu_usage"],
                "available_ram": report["available_ram"],
                "score": round(score, 2)
            })

        return sorted(
            eligible_peers,
            key=lambda peer: (peer["score"], peer["node_id"])
        )

    def select_peer(self, exclude_node_ids=None):
        """Select the most suitable available peer."""

        ranked_peers = self.rank_peers(exclude_node_ids)

        if not ranked_peers:
            return None

        return ranked_peers[0]["node_id"]


if __name__ == "__main__":
    print("Resource Scheduler module loaded successfully.")
