"""Append-only base for audit/history tables (OpportunityEvent, StatusEvent).

Product code can insert history rows but cannot edit or delete them through
the ORM instance API (AC6.2, UA-2 D2/D3). This is a guard against accidental
edits, not a tamper-proof audit store: raw SQL and bulk queryset updates are
outside its scope.
"""

from django.db import models


class AppendOnlyError(Exception):
    pass


class AppendOnlyModel(models.Model):
    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.pk is not None and not self._state.adding:
            raise AppendOnlyError(f"{type(self).__name__} rows are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise AppendOnlyError(f"{type(self).__name__} rows are append-only.")
