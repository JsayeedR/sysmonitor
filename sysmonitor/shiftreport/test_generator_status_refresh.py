from datetime import date, datetime

from django.contrib.auth.models import User
from django.test import TestCase

from monitor.models import GeneratorModeLog

from .models import ShiftHandoverContact, ShiftReport
from .services import BDT, automatic_generator_status, shift_window
from .views import _a91_refresh_unsent_operational_snapshot


class GeneratorStatusRefreshTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(username='engineer')
        self.log('Gen-02', datetime(2026, 12, 26, 11, 43))
        self.start, self.end = shift_window(date(2026, 12, 30), 'MORNING')
        self.old_text = automatic_generator_status(self.start, self.end)

    def log(self, generator, when):
        GeneratorModeLog.objects.create(
            generator=generator, switched_at=BDT.localize(when), note='note')

    def draft(self, text):
        contact = ShiftHandoverContact.objects.create(
            name='Next', email='next@example.com')
        return ShiftReport.objects.create(
            handover_to=contact,
            report_date=date(2026, 12, 30), shift='MORNING',
            shift_start=self.start, shift_end=self.end,
            prepared_by=self.user, generator_status_text=text)

    def test_untouched_draft_picks_up_new_entry(self):
        report = self.draft(self.old_text.replace('\n', '\r\n'))
        self.log('Gen-01', datetime(2026, 12, 30, 10, 31))
        _a91_refresh_unsent_operational_snapshot(report)
        report.refresh_from_db()
        self.assertTrue(report.generator_status_text.startswith('Gen-01 '))

    def test_engineer_text_is_kept(self):
        report = self.draft('My own wording')
        self.log('Gen-01', datetime(2026, 12, 30, 10, 31))
        _a91_refresh_unsent_operational_snapshot(report)
        report.refresh_from_db()
        self.assertEqual(report.generator_status_text, 'My own wording')
