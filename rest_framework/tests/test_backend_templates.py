from unittest import TestCase

from django.test import RequestFactory, override_settings
from rest_framework.renderers import (
    BrowsableAPIRenderer, HTMLFormRenderer, StaticHTMLRenderer, TemplateHTMLRenderer,
)
from rest_framework.response import Response


TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "OPTIONS": {
        "loaders": [("django.template.loaders.locmem.Loader", {
            "example.html": "{{ object }} {{ request.path }}",
            "rest_framework/form.html": "{{ form }} {{ request.path }}",
            "rest_framework/api.html": "{{ object }} {{ request.path }}",
            "403.html": "{{ status_code }} {{ request.path }}",
        })],
        "context_processors": ["django.template.context_processors.request"],
    },
}]


class ContextBrowsableRenderer(BrowsableAPIRenderer):
    def get_context(self, data, accepted_media_type, renderer_context):
        return data


class BackendTemplateTests(TestCase):
    def setUp(self):
        self.settings_override = override_settings(TEMPLATES=TEMPLATES)
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)
        self.request = RequestFactory().get("/renderer-context/")
        self.response = Response(template_name="example.html")
        self.context = {"request": self.request, "response": self.response, "view": object()}

    def test_template_data_context(self):
        html = TemplateHTMLRenderer().render({"object": "Value"}, renderer_context=self.context)
        self.assertEqual(html, "Value ")

    def test_form_data_context(self):
        html = HTMLFormRenderer().render("Value", renderer_context=self.context)
        self.assertEqual(html, "Value ")

    def test_browsable_data_context(self):
        html = ContextBrowsableRenderer().render({"object": "Value"}, renderer_context=self.context)
        self.assertEqual(html, "Value ")

    def test_static_error_backend_template(self):
        self.response.status_code = 403
        self.response.exception = True
        html = StaticHTMLRenderer().render({}, renderer_context=self.context)
        self.assertEqual(html, "403 ")

    def test_missing_error_template_retains_fallback(self):
        self.response.status_code = 404
        self.response.exception = True
        html = TemplateHTMLRenderer().render({}, renderer_context=self.context)
        self.assertEqual(html, "404 Not Found")
