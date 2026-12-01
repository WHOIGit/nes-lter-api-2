from django.test import TestCase

# Create your tests here.

from io import StringIO

import pandas as pd
from django.test import SimpleTestCase

from core.utils import truncate_to_seconds


class TruncateToSecondsTests(SimpleTestCase):
    def test_series_truncates_and_csv_is_uniform(self):
        s = pd.to_datetime(pd.Series([
            '2017-05-03 13:59:18.313', '2017-05-03 13:59:19', '2017-05-03 13:59:19.999',
        ]), utc=True, format='ISO8601')
        df = pd.DataFrame({'date': truncate_to_seconds(s)})
        buf = StringIO()
        df.to_csv(buf, index=False)
        self.assertEqual(buf.getvalue().splitlines()[1:], [
            '2017-05-03 13:59:18+00:00',
            '2017-05-03 13:59:19+00:00',
            '2017-05-03 13:59:19+00:00',
        ])

    def test_truncates_not_rounds(self):
        ts = pd.Timestamp('2017-05-03 23:59:59.999', tz='UTC')
        self.assertEqual(truncate_to_seconds(ts), pd.Timestamp('2017-05-03 23:59:59', tz='UTC'))

    def test_nat_passes_through(self):
        s = pd.to_datetime(pd.Series(['2017-05-03 13:59:18.5', None]), utc=True)
        self.assertTrue(pd.isna(truncate_to_seconds(s).iloc[1]))
