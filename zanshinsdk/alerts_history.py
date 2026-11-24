# -*- coding: utf-8 -*-
"""
This module allows persistent iteration of alerts. Some use cases include opening tickets based
on new alerts, or even automating responses for some high-confidence alerts.
"""

from typing import Dict, Iterator

from zanshinsdk.iterator import _FilePersistentAlertsIterator


class FilePersistentAlertsIterator(_FilePersistentAlertsIterator):
    def __init__(self, filename, scan_target_ids, *args, **kwargs):
        super(FilePersistentAlertsIterator, self).__init__(
            field_name="scan_target_ids", filter_ids=scan_target_ids, *args, **kwargs
        )
        self._filename = filename

    def _load_alerts(self) -> Iterator[Dict]:
        return self.client.iter_alerts_history(
            organization_id=self.persistence_entry.organization_id,
            scan_target_ids=self.persistence_entry.filter_ids,
            cursor=self.persistence_entry.cursor,
        )
