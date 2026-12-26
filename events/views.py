from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import Attribute, Event, Feedback, Result, User
from .serializers import (
    AttributeSerializer, EventAttributeSerializer, EventSerializer, FeedbackSerializer,
    RegistrationSerializer, ResultSerializer, SignupSerializer, StageSerializer,
    StatusSerializer,
)


class IsOrganizer(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == User.Role.ORGANIZER


class IsParticipant(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == User.Role.PARTICIPANT


TRANSITIONS = {
    Event.Status.DRAFT: Event.Status.PUBLISHED,
    Event.Status.PUBLISHED: Event.Status.CLOSED,
    Event.Status.CLOSED: Event.Status.FINISHED,
}


def event_details(queryset):
    return queryset.prefetch_related("stages", "attributes__attribute")


def owned_event(request, event_id, lock=False):
    queryset = Event.objects.filter(organizer=request.user)
    if lock:
        queryset = queryset.select_for_update()
    return get_object_or_404(queryset, pk=event_id)


class Signup(generics.CreateAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = SignupSerializer


class PublicEvents(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = EventSerializer
    queryset = event_details(Event.objects.filter(status=Event.Status.PUBLISHED).order_by("id"))


class PublicEvent(generics.RetrieveAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = EventSerializer
    queryset = PublicEvents.queryset


class PublicResult(generics.RetrieveAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = ResultSerializer
    queryset = Result.objects.filter(event__status=Event.Status.FINISHED)
    lookup_field = "event_id"


class OrganizerEvents(generics.ListCreateAPIView):
    permission_classes = [IsOrganizer]
    serializer_class = EventSerializer

    def get_queryset(self):
        return event_details(Event.objects.filter(organizer=self.request.user).order_by("id"))

    def perform_create(self, serializer):
        serializer.save(organizer=self.request.user)


@api_view(["GET", "PATCH"])
@permission_classes([IsOrganizer])
@transaction.atomic
def organizer_event(request, event_id):
    event = owned_event(request, event_id, lock=request.method == "PATCH")
    if request.method == "PATCH":
        serializer = EventSerializer(event, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    return Response(EventSerializer(event).data)


@api_view(["POST"])
@permission_classes([IsOrganizer])
@transaction.atomic
def change_status(request, event_id):
    event = owned_event(request, event_id, lock=True)
    serializer = StatusSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    next_status = serializer.validated_data["status"]
    if TRANSITIONS.get(event.status) != next_status:
        raise ValidationError({"status": "This status change is not allowed."})
    if next_status == Event.Status.PUBLISHED and event.ends_at <= timezone.now():
        raise ValidationError({"status": "An event that has already ended cannot be published."})
    if next_status == Event.Status.FINISHED and event.ends_at > timezone.now():
        raise ValidationError({"status": "Wait until the event ends."})
    event.status = next_status
    event.save(update_fields=["status"])
    return Response(EventSerializer(event).data)


@api_view(["GET", "POST"])
@permission_classes([IsOrganizer])
@transaction.atomic
def stages(request, event_id):
    event = owned_event(request, event_id, lock=request.method == "POST")
    if request.method == "GET":
        return Response(StageSerializer(event.stages.all(), many=True).data)
    serializer = StageSerializer(data=request.data, context={"event": event})
    serializer.is_valid(raise_exception=True)
    serializer.save(event=event)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsOrganizer])
@transaction.atomic
def stage_detail(request, event_id, stage_id):
    event = owned_event(request, event_id, lock=request.method != "GET")
    stage = get_object_or_404(event.stages, pk=stage_id)
    if request.method == "DELETE":
        stage.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    if request.method == "PATCH":
        serializer = StageSerializer(stage, data=request.data, partial=True, context={"event": event})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    return Response(StageSerializer(stage).data)


class AttributeList(generics.ListCreateAPIView):
    permission_classes = [IsOrganizer]
    serializer_class = AttributeSerializer
    queryset = Attribute.objects.order_by("name")


@api_view(["GET", "POST"])
@permission_classes([IsOrganizer])
@transaction.atomic
def event_attributes(request, event_id):
    event = owned_event(request, event_id, lock=request.method == "POST")
    if request.method == "GET":
        return Response(EventAttributeSerializer(event.attributes.select_related("attribute"), many=True).data)
    serializer = EventAttributeSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save(event=event)
    return Response(serializer.data)


@api_view(["DELETE"])
@permission_classes([IsOrganizer])
@transaction.atomic
def remove_event_attribute(request, event_id, attribute_id):
    event = owned_event(request, event_id, lock=True)
    get_object_or_404(event.attributes, attribute_id=attribute_id).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
@permission_classes([IsParticipant])
@transaction.atomic
def register(request, event_id):
    event = get_object_or_404(Event.objects.select_for_update(), pk=event_id, status=Event.Status.PUBLISHED)
    if event.ends_at <= timezone.now():
        raise ValidationError("The event has already ended.")
    if event.registrations.filter(participant=request.user).exists():
        raise ValidationError("You already registered for this event.")
    if event.registrations.count() >= event.capacity:
        raise ValidationError("This event is full.")
    registration = event.registrations.create(participant=request.user)
    return Response(RegistrationSerializer(registration).data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsParticipant])
def my_registrations(request):
    registrations = request.user.registration_set.select_related("event", "participant").order_by("-id")
    return Response(RegistrationSerializer(registrations, many=True).data)


@api_view(["GET"])
@permission_classes([IsOrganizer])
def participants(request, event_id):
    event = owned_event(request, event_id)
    registrations = event.registrations.select_related("event", "participant").order_by("id")
    return Response(RegistrationSerializer(registrations, many=True).data)


@api_view(["POST"])
@permission_classes([IsParticipant])
@transaction.atomic
def submit_feedback(request, event_id):
    event = get_object_or_404(Event.objects.select_for_update(), pk=event_id, status=Event.Status.FINISHED)
    registration = get_object_or_404(event.registrations, participant=request.user)
    if Feedback.objects.filter(registration=registration).exists():
        raise ValidationError("You already submitted feedback for this event.")
    serializer = FeedbackSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save(registration=registration)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsOrganizer])
def event_feedback(request, event_id):
    event = owned_event(request, event_id)
    feedback = Feedback.objects.filter(registration__event=event).order_by("id")
    return Response(FeedbackSerializer(feedback, many=True).data)


@api_view(["PUT"])
@permission_classes([IsOrganizer])
@transaction.atomic
def publish_result(request, event_id):
    event = owned_event(request, event_id, lock=True)
    if event.status != Event.Status.FINISHED:
        raise ValidationError("Results can only be published after the event finishes.")
    serializer = ResultSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    result, created = Result.objects.update_or_create(event=event, defaults=serializer.validated_data)
    return Response(ResultSerializer(result).data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
