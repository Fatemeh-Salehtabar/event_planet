from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        PARTICIPANT = "participant", "Participant"
        ORGANIZER = "organizer", "Organizer"

    role = models.CharField(max_length=16, choices=Role.choices, default=Role.PARTICIPANT)


class Event(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        CLOSED = "closed", "Closed"
        FINISHED = "finished", "Finished"

    organizer = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=150)
    description = models.TextField()
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    capacity = models.PositiveIntegerField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)


class Stage(models.Model):
    event = models.ForeignKey(Event, related_name="stages", on_delete=models.CASCADE)
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField()
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()

    class Meta:
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(fields=["event", "order"], name="unique_event_stage_order"),
        ]


class Attribute(models.Model):
    class Kind(models.TextChoices):
        TEXT = "text", "Text"
        INTEGER = "integer", "Integer"
        BOOLEAN = "boolean", "Boolean"

    name = models.CharField(max_length=100, unique=True)
    kind = models.CharField(max_length=10, choices=Kind.choices)


class EventAttribute(models.Model):
    event = models.ForeignKey(Event, related_name="attributes", on_delete=models.CASCADE)
    attribute = models.ForeignKey(Attribute, on_delete=models.PROTECT)
    text_value = models.TextField(null=True, blank=True)
    integer_value = models.IntegerField(null=True, blank=True)
    boolean_value = models.BooleanField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["event", "attribute"], name="unique_event_attribute"),
        ]


class Registration(models.Model):
    event = models.ForeignKey(Event, related_name="registrations", on_delete=models.CASCADE)
    participant = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["event", "participant"], name="unique_event_registration"),
        ]


class Feedback(models.Model):
    registration = models.OneToOneField(Registration, on_delete=models.CASCADE)
    comment = models.TextField()


class Result(models.Model):
    event = models.OneToOneField(Event, related_name="result", on_delete=models.CASCADE)
    summary = models.TextField()
    published_at = models.DateTimeField(auto_now_add=True)
