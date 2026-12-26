from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from events import views

public_urls = [
    path("events/", views.PublicEvents.as_view()),
    path("events/<int:pk>/", views.PublicEvent.as_view()),
    path("events/<int:event_id>/result/", views.PublicResult.as_view()),
]

participant_urls = [
    path("registrations/", views.my_registrations),
    path("events/<int:event_id>/register/", views.register),
    path("events/<int:event_id>/feedback/", views.submit_feedback),
]

organizer_urls = [
    path("attributes/", views.AttributeList.as_view()),
    path("events/", views.OrganizerEvents.as_view()),
    path("events/<int:event_id>/", views.organizer_event),
    path("events/<int:event_id>/status/", views.change_status),
    path("events/<int:event_id>/stages/", views.stages),
    path("events/<int:event_id>/stages/<int:stage_id>/", views.stage_detail),
    path("events/<int:event_id>/attributes/", views.event_attributes),
    path("events/<int:event_id>/attributes/<int:attribute_id>/", views.remove_event_attribute),
    path("events/<int:event_id>/participants/", views.participants),
    path("events/<int:event_id>/feedback/", views.event_feedback),
    path("events/<int:event_id>/result/", views.publish_result),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/signup/", views.Signup.as_view()),
    path("api/auth/token/", TokenObtainPairView.as_view()),
    path("api/auth/token/refresh/", TokenRefreshView.as_view()),
    path("api/public/", include(public_urls)),
    path("api/participant/", include(participant_urls)),
    path("api/organizer/", include(organizer_urls)),
]
