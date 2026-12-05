import datetime
from io import BytesIO
import json
from pathlib import Path
import shutil
from types import SimpleNamespace
from unittest import skipUnless

from django.conf import settings
from django.contrib.auth.models import User
from django.core import mail
from django.template.loader import render_to_string
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import translation
from lxml import etree

from indigo_api.exporters import HTMLExporter, PDFExporter
from indigo_api.models import Country, Document, Language, Task, Work
from indigo_app.context_processors import js_i18n
from indigo_app.notifications import notifier
from indigo_app.tests.utils import TEST_STORAGES
from indigo_social.default_badges import ContributorBadge


@override_settings(STORAGES=TEST_STORAGES)
class RussianTranslationTest(SimpleTestCase):
    def test_javascript_uses_request_language_and_available_catalogs(self):
        with translation.override('ru'):
            config = js_i18n(None)
        self.assertEqual(config['lng'], 'ru')
        self.assertEqual(config['load'], 'languageOnly')
        self.assertIn('ru', config['supportedLngs'])
        self.assertIn('ru.json', config['loadPaths']['indigo_app-ru'])
        self.assertEqual(config['fallbackLng'], 'en')

    def test_russian_plural_boundaries(self):
        with translation.override('ru'):
            for number, ending in [(0, 'задач'), (1, 'задача'), (2, 'задачи'),
                                   (5, 'задач'), (11, 'задач'), (21, 'задача'),
                                   (22, 'задачи'), (25, 'задач'), (101, 'задача'), (111, 'задач')]:
                with self.subTest(number=number):
                    result = translation.ngettext('%(count)s task', '%(count)s tasks', number)
                    self.assertEqual(result % {'count': number}, f'{number} {ending}')

    def test_handlebars_templates_keep_bindings_and_translate_labels(self):
        with translation.override('ru'):
            activity = render_to_string('indigo_api/document/_activity.html')
            attachments = render_to_string('indigo_api/document/_attachments.html')
            references = render_to_string('indigo_api/document/_references.html')
        self.assertIn('{{ user.display_name }}', activity)
        self.assertIn('Право на сохранение', activity)
        self.assertIn('Перетащите файл сюда', attachments)
        self.assertIn('{{ filename }}', attachments)
        self.assertIn('В документе нет ссылок на другие акты.', references)

    def test_badge_translation_does_not_change_permission_group(self):
        badge = ContributorBadge()
        with translation.override('ru'):
            self.assertEqual(str(badge.name), 'Участник')
            self.assertEqual(badge.group_name, 'Contributor Badge')
        with translation.override('en'):
            self.assertEqual(str(badge.name), 'Contributor')


@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class RussianWorkflowTest(TestCase):
    fixtures = ['languages_data', 'countries', 'user', 'editor']

    def setUp(self):
        self.user = User.objects.get(username='email@example.com')
        self.client.force_login(self.user)

    def test_profile_saves_russian_cookie_and_localizes_next_request(self):
        country = Country.objects.first()
        response = self.client.post('/accounts/profile/', {
            'first_name': 'Иван', 'last_name': 'Иванов', 'username': 'russian-editor',
            'country': country.pk, 'language': 'ru',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.cookies[settings.LANGUAGE_COOKIE_NAME].value, 'ru')
        self.user.editor.refresh_from_db()
        self.assertEqual(self.user.editor.language, 'ru')
        response = self.client.get('/accounts/profile/', HTTP_ACCEPT_LANGUAGE='en')
        self.assertContains(response, '<html lang="ru">')
        self.assertContains(response, 'Редактировать профиль')
        self.assertContains(response, 'Сохранить')
        self.assertEqual(json.loads(response.context['JS_I18N'])['lng'], 'ru')
        # A cookie switch back still uses the original English catalog.
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = 'en'
        self.assertContains(self.client.get('/accounts/profile/'), '<html lang="en">')

    def test_guest_login_respects_language_header(self):
        self.client.logout()
        response = self.client.get('/accounts/login/', HTTP_ACCEPT_LANGUAGE='ru-RU,ru;q=0.9,en;q=0.8')
        self.assertContains(response, '<html lang="ru">')
        self.assertContains(response, 'Войти')

    def test_document_type_labels_translate_without_changing_codes(self):
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = 'ru'
        response = self.client.get('/places/za/works/new')
        self.assertEqual(response.status_code, 200)
        choices = dict(response.context['form'].fields['frbr_doctype'].choices)
        self.assertEqual(str(choices['act']), 'Закон')
        self.assertEqual(str(choices['statement']), 'Заявление')
        self.assertEqual(str(choices['doc']), 'Документ')

    def test_notification_uses_recipient_language_and_restores_caller(self):
        self.user.editor.language = 'ru'
        self.user.editor.save()
        with translation.override('fr'):
            notifier.send_templated_email('badge_awarded', self.user, {
                'badge': ContributorBadge(), 'recipient': self.user,
            })
            self.assertEqual(translation.get_language(), 'fr')
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Новое достижение', mail.outbox[0].subject)
        self.assertIn('Участник', mail.outbox[0].subject)

    def test_bulk_block_plural_message_and_persisted_state(self):
        country = Country.objects.get(country__pk='ZA')
        tasks = [Task.objects.create(title=f'Task {i}', country=country, created_by_user=self.user)
                 for i in range(2)]
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = 'ru'
        response = self.client.post('/places/za/tasks/block', {'tasks': [task.pk for task in tasks]},
                                    HTTP_REFERER='/places/za/tasks')
        self.assertEqual(response.status_code, 302)
        messages = [str(message) for message in response.wsgi_request._messages]
        self.assertIn('Заблокированы 2 задачи', messages)
        for task in tasks:
            task.refresh_from_db()
            self.assertEqual(task.state, Task.BLOCKED)

    def test_activity_verbs_display_in_russian_without_modifying_event(self):
        task = Task(title='Example', country=Country.objects.first())
        action = SimpleNamespace(verb='created', actor=self.user, action_object=task, timestamp=None)
        with translation.override('ru'):
            html = render_to_string('indigo_app/actions/_action.html', {
                'action': action, 'this_task': True, 'ignore_place': True,
            })
        self.assertIn('создано', html)
        self.assertEqual(action.verb, 'created')


@override_settings(STORAGES=TEST_STORAGES)
class RussianExportTest(TestCase):
    fixtures = ['languages_data', 'countries', 'user', 'taxonomy_topics', 'work']

    def document(self, language):
        language, _ = Language.objects.get_or_create(language_id=language)
        work = Work.objects.get(frbr_uri='/akn/za/act/1998/2')
        fixture = Path(__file__).resolve().parents[2] / 'indigo_api/tests/pdf_fixtures/basic_in.xml'
        root = etree.fromstring(fixture.read_bytes())
        paragraph = root.find('.//{http://docs.oasis-open.org/legaldocml/ns/akn/3.0}p')
        paragraph.text = 'Проверка кириллицы и буквы ё.'
        document = Document(work=work, title='Русский документ', language=language,
                            created_by_user=User.objects.first(),
                            expression_date=datetime.date(2026, 12, 5), document_xml=etree.tostring(root, encoding='unicode'))
        document.copy_attributes()
        document.save()
        return document

    def test_coverpage_follows_document_language_and_preserves_ui_language(self):
        english = self.document('en')
        russian = self.document('ru')
        with translation.override('ru'):
            html = HTMLExporter().render_coverpage(english)
            self.assertIn('Not commenced', html)
            self.assertNotIn('Не вступил в силу', html)
            self.assertEqual(translation.get_language(), 'ru')
        with translation.override('en'):
            html = HTMLExporter().render_coverpage(russian)
            self.assertIn('Не вступил в силу', html)
            self.assertEqual(translation.get_language(), 'en')
        self.assertIn('/rus@', russian.expression_uri.expression_uri())

    @skipUnless(shutil.which(settings.FOP_CMD), 'Apache FOP is required for Cyrillic PDF round-trip')
    def test_cyrillic_pdf_text_round_trip(self):
        from pypdf import PdfReader

        with translation.override('en'):
            data = PDFExporter().render(self.document('ru'))
        self.assertTrue(data.startswith(b'%PDF-'))
        reader = PdfReader(BytesIO(data))
        text = '\n'.join(page.extract_text() for page in reader.pages)
        self.assertIn('Русский документ', text)
        self.assertIn('Проверка кириллицы и буквы ё.', text)
