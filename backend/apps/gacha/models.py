from django.conf import settings
from django.db import models


class GameAccount(models.Model):
    SERVER_CHOICES = [
        ("cn", "国服"),
        ("global", "国际服"),
    ]

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="game_accounts")
    nickname = models.CharField(max_length=64)
    uid = models.CharField(max_length=32)
    server = models.CharField(max_length=16, choices=SERVER_CHOICES, default="cn")
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("owner", "uid", "server")]
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return f"{self.nickname} ({self.uid})"


class GachaRecord(models.Model):
    POOL_CHOICES = [
        ("featured_character", "角色活动唤取"),
        ("featured_weapon", "武器活动唤取"),
        ("standard_character", "常驻角色唤取"),
        ("standard_weapon", "常驻武器唤取"),
        ("beginner", "新手唤取"),
        ("other", "其他"),
    ]
    RARITY_CHOICES = [(3, "三星"), (4, "四星"), (5, "五星")]

    account = models.ForeignKey(GameAccount, on_delete=models.CASCADE, related_name="records")
    pool_type = models.CharField(max_length=32, choices=POOL_CHOICES)
    item_name = models.CharField(max_length=80)
    rarity = models.PositiveSmallIntegerField(choices=RARITY_CHOICES)
    pulled_at = models.DateTimeField()
    pull_index = models.PositiveIntegerField(help_text="该账号内按时间递增的抽卡序号")
    external_id = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pulled_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["account", "external_id"],
                condition=~models.Q(external_id=""),
                name="uniq_account_external_gacha_id",
            ),
            models.UniqueConstraint(fields=["account", "pull_index"], name="uniq_account_pull_index"),
        ]

    def __str__(self) -> str:
        return f"{self.item_name} {self.rarity}★"

