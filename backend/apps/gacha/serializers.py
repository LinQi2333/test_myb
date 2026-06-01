from rest_framework import serializers

from .models import GachaRecord, GameAccount
from .services import analyze_account


class GameAccountSerializer(serializers.ModelSerializer):
    record_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = GameAccount
        fields = ["id", "nickname", "uid", "server", "note", "record_count", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]


class GachaRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = GachaRecord
        fields = [
            "id",
            "account",
            "pool_type",
            "item_name",
            "rarity",
            "pulled_at",
            "pull_index",
            "external_id",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def validate_account(self, account):
        if account.owner != self.context["request"].user:
            raise serializers.ValidationError("不能操作其他用户的游戏账号")
        return account


class GachaImportItemSerializer(serializers.Serializer):
    pool_type = serializers.ChoiceField(choices=GachaRecord.POOL_CHOICES)
    item_name = serializers.CharField(max_length=80)
    rarity = serializers.ChoiceField(choices=[3, 4, 5])
    pulled_at = serializers.DateTimeField()
    pull_index = serializers.IntegerField(min_value=1)
    external_id = serializers.CharField(max_length=80, required=False, allow_blank=True)


class GachaImportSerializer(serializers.Serializer):
    records = GachaImportItemSerializer(many=True)


class WuwaGachaSyncSerializer(serializers.Serializer):
    record_url = serializers.URLField()


class AccountAnalysisSerializer(serializers.Serializer):
    def to_representation(self, account):
        return analyze_account(account)
