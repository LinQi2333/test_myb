from django.db.models import Count
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import GachaRecord, GameAccount
from .serializers import (
    AccountAnalysisSerializer,
    GachaImportSerializer,
    GachaRecordSerializer,
    GameAccountSerializer,
    WuwaGachaSyncSerializer,
)
from .services import fetch_wuwa_gacha_records, import_normalized_records


class GameAccountViewSet(viewsets.ModelViewSet):
    serializer_class = GameAccountSerializer

    def get_queryset(self):
        return (
            GameAccount.objects.filter(owner=self.request.user)
            .annotate(record_count=Count("records"))
            .order_by("-updated_at")
        )

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @action(detail=True, methods=["get"])
    def analysis(self, request, pk=None):
        account = self.get_object()
        return Response(AccountAnalysisSerializer(account).data)

    @action(detail=True, methods=["post"])
    def import_records(self, request, pk=None):
        account = self.get_object()
        serializer = GachaImportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        created = 0
        skipped = 0

        for item in serializer.validated_data["records"]:
            external_id = item.get("external_id", "")
            lookup = {"account": account}
            if external_id:
                lookup["external_id"] = external_id
            else:
                lookup["pull_index"] = item["pull_index"]

            _, was_created = GachaRecord.objects.get_or_create(
                **lookup,
                defaults={
                    "pool_type": item["pool_type"],
                    "item_name": item["item_name"],
                    "rarity": item["rarity"],
                    "pulled_at": item["pulled_at"],
                    "pull_index": item["pull_index"],
                    "external_id": external_id,
                },
            )
            created += int(was_created)
            skipped += int(not was_created)

        return Response({"created": created, "skipped": skipped}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="sync-wuwa-records")
    def sync_wuwa_records(self, request, pk=None):
        account = self.get_object()
        serializer = WuwaGachaSyncSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        records = fetch_wuwa_gacha_records(serializer.validated_data["record_url"])
        result = import_normalized_records(account, records)
        return Response(result, status=status.HTTP_201_CREATED)


class GachaRecordViewSet(viewsets.ModelViewSet):
    serializer_class = GachaRecordSerializer

    def get_queryset(self):
        queryset = GachaRecord.objects.filter(account__owner=self.request.user).select_related("account")
        account_id = self.request.query_params.get("account")
        if account_id:
            queryset = queryset.filter(account_id=account_id)
        return queryset
