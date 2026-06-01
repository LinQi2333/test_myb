# Generated manually for the initial project scaffold.
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="GameAccount",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nickname", models.CharField(max_length=64)),
                ("uid", models.CharField(max_length=32)),
                (
                    "server",
                    models.CharField(
                        choices=[("cn", "国服"), ("global", "国际服")],
                        default="cn",
                        max_length=16,
                    ),
                ),
                ("note", models.CharField(blank=True, max_length=255)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "owner",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="game_accounts",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "ordering": ["-updated_at"],
                "unique_together": {("owner", "uid", "server")},
            },
        ),
        migrations.CreateModel(
            name="GachaRecord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                (
                    "pool_type",
                    models.CharField(
                        choices=[
                            ("featured_character", "角色活动唤取"),
                            ("featured_weapon", "武器活动唤取"),
                            ("standard_character", "常驻角色唤取"),
                            ("standard_weapon", "常驻武器唤取"),
                            ("beginner", "新手唤取"),
                            ("other", "其他"),
                        ],
                        max_length=32,
                    ),
                ),
                ("item_name", models.CharField(max_length=80)),
                ("rarity", models.PositiveSmallIntegerField(choices=[(3, "三星"), (4, "四星"), (5, "五星")])),
                ("pulled_at", models.DateTimeField()),
                ("pull_index", models.PositiveIntegerField(help_text="该账号内按时间递增的抽卡序号")),
                ("external_id", models.CharField(blank=True, max_length=80)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "account",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="records",
                        to="gacha.gameaccount",
                    ),
                ),
            ],
            options={
                "ordering": ["-pulled_at", "-id"],
            },
        ),
        migrations.AddConstraint(
            model_name="gacharecord",
            constraint=models.UniqueConstraint(
                condition=models.Q(("external_id", ""), _negated=True),
                fields=("account", "external_id"),
                name="uniq_account_external_gacha_id",
            ),
        ),
        migrations.AddConstraint(
            model_name="gacharecord",
            constraint=models.UniqueConstraint(
                fields=("account", "pull_index"),
                name="uniq_account_pull_index",
            ),
        ),
    ]

