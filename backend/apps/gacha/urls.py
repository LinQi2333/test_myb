from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import GachaRecordViewSet, GameAccountViewSet

router = DefaultRouter()
router.register("game-accounts", GameAccountViewSet, basename="game-account")
router.register("gacha-records", GachaRecordViewSet, basename="gacha-record")

urlpatterns = [
    path("", include(router.urls)),
]

