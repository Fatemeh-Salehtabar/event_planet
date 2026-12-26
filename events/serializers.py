from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Attribute, Event, EventAttribute, Feedback, Registration, Result, Stage, User


class SignupSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = User
        fields = ["id", "username", "password", "role"]

    def validate(self, attrs):
        try:
            validate_password(attrs["password"], User(username=attrs["username"]))
        except DjangoValidationError as error:
            raise serializers.ValidationError({"password": error.messages})
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class StageSerializer(serializers.ModelSerializer):
    order = serializers.IntegerField(min_value=1, max_value=2147483647)

    class Meta:
        model = Stage
        fields = ["id", "title", "description", "order", "starts_at", "ends_at"]

    def validate(self, attrs):
        event = self.context["event"]
        start = attrs.get("starts_at", getattr(self.instance, "starts_at", None))
        end = attrs.get("ends_at", getattr(self.instance, "ends_at", None))
        order = attrs.get("order", getattr(self.instance, "order", None))
        if not event.starts_at <= start < end <= event.ends_at:
            raise serializers.ValidationError("The stage must fit inside the event dates.")
        if event.stages.exclude(pk=getattr(self.instance, "pk", None)).filter(order=order).exists():
            raise serializers.ValidationError({"order": "This position is already in use."})
        return attrs


class AttributeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attribute
        fields = ["id", "name", "kind"]


class AttributeValueField(serializers.Field):
    def to_internal_value(self, data):
        return data


class EventAttributeSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    attribute = serializers.PrimaryKeyRelatedField(queryset=Attribute.objects.all())
    value = AttributeValueField()

    def validate(self, attrs):
        attribute = attrs["attribute"]
        value = attrs["value"]
        expected_type = {"text": str, "integer": int, "boolean": bool}[attribute.kind]
        if type(value) is not expected_type:
            raise serializers.ValidationError({"value": f"Expected a {attribute.kind} value."})
        if expected_type is int and not -(2 ** 31) <= value < 2 ** 31:
            raise serializers.ValidationError({"value": "Integer is outside the supported range."})
        return attrs

    def create(self, validated_data):
        attribute = validated_data["attribute"]
        values = dict.fromkeys(["text_value", "integer_value", "boolean_value"])
        values[f"{attribute.kind}_value"] = validated_data["value"]
        item, _ = EventAttribute.objects.update_or_create(
            event=validated_data["event"], attribute=attribute, defaults=values,
        )
        return item

    def to_representation(self, instance):
        attribute = instance.attribute
        return {
            "id": instance.pk,
            "attribute": attribute.pk,
            "name": attribute.name,
            "kind": attribute.kind,
            "value": getattr(instance, f"{attribute.kind}_value"),
        }


class EventSerializer(serializers.ModelSerializer):
    capacity = serializers.IntegerField(min_value=1, max_value=2147483647)
    stages = StageSerializer(many=True, read_only=True)
    attributes = EventAttributeSerializer(many=True, read_only=True)

    class Meta:
        model = Event
        fields = [
            "id", "organizer", "title", "description", "starts_at", "ends_at",
            "capacity", "status", "stages", "attributes",
        ]
        read_only_fields = ["organizer", "status"]

    def validate(self, attrs):
        start = attrs.get("starts_at", getattr(self.instance, "starts_at", None))
        end = attrs.get("ends_at", getattr(self.instance, "ends_at", None))
        if start >= end:
            raise serializers.ValidationError({"ends_at": "End must be after start."})
        if self.instance:
            stages = self.instance.stages
            if stages.filter(starts_at__lt=start).exists() or stages.filter(ends_at__gt=end).exists():
                raise serializers.ValidationError("Existing stages must fit inside the event dates.")
            if "capacity" in attrs and attrs["capacity"] < self.instance.registrations.count():
                raise serializers.ValidationError({"capacity": "Capacity is below the registration count."})
        return attrs


class StatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Event.Status.choices)


class RegistrationSerializer(serializers.ModelSerializer):
    event_title = serializers.CharField(source="event.title", read_only=True)
    event_status = serializers.CharField(source="event.status", read_only=True)
    username = serializers.CharField(source="participant.username", read_only=True)

    class Meta:
        model = Registration
        fields = ["id", "event", "event_title", "event_status", "participant", "username", "created_at"]


class FeedbackSerializer(serializers.ModelSerializer):
    class Meta:
        model = Feedback
        fields = ["id", "registration", "comment"]
        read_only_fields = ["registration"]


class ResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = Result
        fields = ["event", "summary", "published_at"]
        read_only_fields = ["event", "published_at"]
