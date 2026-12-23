from __future__ import unicode_literals
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericRelation, GenericForeignKey
from django.db import models
from django.test import TestCase
from rest_framework import serializers
from rest_framework.compat import python_2_unicode_compatible


@python_2_unicode_compatible
class Tag(models.Model):
    """
    Tags have a descriptive slug, and are attached to an arbitrary object.
    """
    tag = models.SlugField()
    notes = models.ManyToManyField("Note", blank=True)
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    tagged_item = GenericForeignKey('content_type', 'object_id')

    def __str__(self):
        return self.tag


@python_2_unicode_compatible
class Bookmark(models.Model):
    """
    A URL bookmark that may have multiple tags attached.
    """
    url = models.URLField()
    tags = GenericRelation(Tag)

    def __str__(self):
        return 'Bookmark: %s' % self.url


@python_2_unicode_compatible
class Note(models.Model):
    """
    A textual note that may have multiple tags attached.
    """
    text = models.TextField()
    tags = GenericRelation(Tag)

    def __str__(self):
        return 'Note: %s' % self.text


class TestGenericRelations(TestCase):
    def setUp(self):
        self.bookmark = Bookmark.objects.create(url='https://www.djangoproject.com/')
        Tag.objects.create(tagged_item=self.bookmark, tag='django')
        Tag.objects.create(tagged_item=self.bookmark, tag='python')
        self.note = Note.objects.create(text='Remember the milk')
        Tag.objects.create(tagged_item=self.note, tag='reminder')

    def test_generic_relation(self):
        """
        Test a relationship that spans a GenericRelation field.
        IE. A reverse generic relationship.
        """

        class BookmarkSerializer(serializers.ModelSerializer):
            tags = serializers.RelatedField(many=True)

            class Meta:
                model = Bookmark
                exclude = ('id',)

        serializer = BookmarkSerializer(self.bookmark)
        expected = {
            'tags': ['django', 'python'],
            'url': 'https://www.djangoproject.com/'
        }
        self.assertEqual(serializer.data, expected)

    def test_generic_relation_by_primary_key(self):
        class BookmarkSerializer(serializers.ModelSerializer):
            tags = serializers.PrimaryKeyRelatedField(many=True)

            class Meta:
                model = Bookmark
                fields = ("tags",)

        tag = self.bookmark.tags.get(tag="python")
        serializer = BookmarkSerializer(self.bookmark, data={"tags": [tag.pk]})
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.assertEqual(list(self.bookmark.tags.all()), [tag])

    def test_generic_nested_relation(self):
        """
        Test saving a GenericRelation field via a nested serializer.
        """

        class TagSerializer(serializers.ModelSerializer):
            class Meta:
                model = Tag
                exclude = ('content_type', 'object_id')

        class BookmarkSerializer(serializers.ModelSerializer):
            tags = TagSerializer()

            class Meta:
                model = Bookmark
                exclude = ('id',)

        data = {
            'url': 'https://docs.djangoproject.com/',
            'tags': [
                {'tag': 'contenttypes'},
                {'tag': 'genericrelations'},
            ]
        }
        serializer = BookmarkSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        serializer.save()
        self.assertEqual(serializer.object.tags.count(), 2)

    def test_replace_nested_tags_with_notes(self):
        class TagSerializer(serializers.ModelSerializer):
            class Meta:
                model = Tag
                fields = ("id", "tag", "notes")

        class BookmarkSerializer(serializers.ModelSerializer):
            tags = TagSerializer(many=True, allow_add_remove=True)

            class Meta:
                model = Bookmark
                fields = ("tags",)

        data = {"tags": [{"tag": "new", "notes": [self.note.pk]}]}
        serializer = BookmarkSerializer(self.bookmark, data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        tag = self.bookmark.tags.get()
        self.assertEqual(tag.tag, "new")
        self.assertEqual(list(tag.notes.all()), [self.note])

        serializer = BookmarkSerializer(self.bookmark, data={"tags": []})
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.assertFalse(self.bookmark.tags.exists())

    def test_save_generic_foreign_key(self):
        class TagSerializer(serializers.ModelSerializer):
            class Meta:
                model = Tag
                fields = ('tag',)

        serializer = TagSerializer()
        tag = self.bookmark.tags.get(tag='django')
        instance = serializer.restore_object({'tagged_item': self.note}, instance=tag)
        serializer.save_object(instance)
        instance.refresh_from_db()
        self.assertEqual(instance.tagged_item, self.note)

        new_tag = serializer.restore_object({'tag': 'new', 'tagged_item': self.note})
        serializer.save_object(new_tag)
        new_tag.refresh_from_db()
        self.assertEqual(new_tag.tagged_item, self.note)

    def test_generic_fk(self):
        """
        Test a relationship that spans a GenericForeignKey field.
        IE. A forward generic relationship.
        """

        class TagSerializer(serializers.ModelSerializer):
            tagged_item = serializers.RelatedField()

            class Meta:
                model = Tag
                exclude = ("id", "content_type", "object_id", "notes")

        serializer = TagSerializer(Tag.objects.all(), many=True)
        expected = [
        {
            'tag': 'django',
            'tagged_item': 'Bookmark: https://www.djangoproject.com/'
        },
        {
            'tag': 'python',
            'tagged_item': 'Bookmark: https://www.djangoproject.com/'
        },
        {
            'tag': 'reminder',
            'tagged_item': 'Note: Remember the milk'
        }
        ]
        self.assertEqual(serializer.data, expected)
