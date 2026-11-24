# -*- coding: utf-8 -*-
"""
This module allows persistent iteration of alerts. Some use cases include opening tickets based
on new alerts, or even automating responses for some high-confidence alerts.
"""

from typing import Dict, Iterator

from zanshinsdk.iterator import _FilePersistentAlertsIterator


class FilePersistentFollowingAlertsIterator(_FilePersistentAlertsIterator):
    def __init__(self, filename, following_ids, *args, **kwargs):
        super(FilePersistentFollowingAlertsIterator, self).__init__(
            field_name="following_ids", filter_ids=following_ids, *args, **kwargs
        )
        self._filename = filename

    def _load_alerts(self) -> Iterator[Dict]:
        return self.client.iter_alerts_following_history(
            organization_id=self.persistence_entry.organization_id,
            following_ids=self.persistence_entry.filter_ids,
            cursor=self.persistence_entry.cursor,
        )
