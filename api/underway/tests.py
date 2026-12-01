import os
import tempfile
from contextlib import contextmanager
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import TestCase

from core.models import Cruise, Underway, Vessel

COMMAND = 'underway.management.commands.importunderwaydata'

# AR underway file: one junk line, then DATE_GMT / TIME_GMT with some
# fractional-second times
AR_CSV = (
    "header line skipped by the importer\n"
    "DATE_GMT, TIME_GMT,SPD\n"
    "2017/05/03,13:59:18.313,8.1\n"
    "2017/05/03,13:59:19,8.2\n"
    "2017/05/03,13:59:20.999,8.3\n"
)


class ImportUnderwayTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        vessel = Vessel.objects.create(designation='R/V', name='Neil Armstrong', short_name='Armstrong', code='ar')
        cls.cruise = Cruise.objects.create(name='ar16', vessel=vessel)

    def run_import(self, csv_text):
        """Run importunderwaydata for ar16 against one canned file; return the stored CSV."""
        stored = {}

        @contextmanager
        def fake_store():
            store = mock.Mock()
            store.put.side_effect = lambda key, data: stored.__setitem__(key, data.decode())
            yield store

        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'ar16_underway_1.csv')
            with open(path, 'w') as f:
                f.write(csv_text)
            with mock.patch(f'{COMMAND}.glob.glob', return_value=[path]), \
                 mock.patch(f'{COMMAND}.get_store', fake_store):
                call_command('importunderwaydata', cruise_name='ar16', stdout=StringIO())
        return stored['ar16_underway.csv']

    def test_dates_truncated_to_whole_seconds(self):
        lines = self.run_import(AR_CSV).splitlines()
        self.assertEqual([line.split(',')[0] for line in lines[1:]], [
            '2017-05-03 13:59:18+00:00',
            '2017-05-03 13:59:19+00:00',
            '2017-05-03 13:59:20+00:00',
        ])

    def test_reimport_replaces_underway_record(self):
        # a stale record with different (untruncated) times, plus a duplicate
        Underway.objects.create(cruise=self.cruise)
        Underway.objects.create(cruise=self.cruise)
        self.run_import(AR_CSV)
        self.run_import(AR_CSV)
        records = Underway.objects.filter(cruise=self.cruise)
        self.assertEqual(records.count(), 1)
        self.assertEqual(records.get().start_datetime.isoformat(), '2017-05-03T13:59:18+00:00')
        self.assertEqual(records.get().end_datetime.isoformat(), '2017-05-03T13:59:20+00:00')
