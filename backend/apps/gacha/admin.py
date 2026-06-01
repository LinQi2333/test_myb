from django.contrib import admin

from .models import GachaRecord, GameAccount


@admin.register(GameAccount)
class GameAccountAdmin(admin.ModelAdmin):
    list_display = ["nickname", "uid", "server", "owner", "updated_at"]
    search_fields = ["nickname", "uid", "owner__username"]
    list_filter = ["server"]


@admin.register(GachaRecord)
class GachaRecordAdmin(admin.ModelAdmin):
    list_display = ["item_name", "rarity", "pool_type", "account", "pulled_at", "pull_index"]
    search_fields = ["item_name", "account__nickname", "account__uid"]
    list_filter = ["rarity", "pool_type"]

