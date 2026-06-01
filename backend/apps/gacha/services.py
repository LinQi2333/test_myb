import json
from collections import Counter, defaultdict
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen

from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import serializers

FIVE_STAR_SOFT_PITY = 65
FIVE_STAR_HARD_PITY = 80
WUWA_CN_GACHA_ENDPOINT = "https://gmserver-api.aki-game2.com/gacha/record/query"
WUWA_GLOBAL_GACHA_ENDPOINT = "https://gmserver-api.aki-game2.net/gacha/record/query"

WUWA_POOL_TYPE_MAP = {
    "1": "featured_character",
    "2": "featured_weapon",
    "3": "standard_character",
    "4": "standard_weapon",
    "5": "beginner",
    "6": "beginner",
    "7": "other",
}


def analyze_account(account):
    records = list(account.records.order_by("pull_index", "pulled_at"))
    total = len(records)
    rarity_counter = Counter(record.rarity for record in records)
    pool_counter = Counter(record.pool_type for record in records)

    five_star_positions = [record.pull_index for record in records if record.rarity == 5]
    intervals = []
    previous = 0
    for position in five_star_positions:
        intervals.append(position - previous)
        previous = position

    pulls_since_last_five = total - previous if previous else total
    average_five_star_pity = round(sum(intervals) / len(intervals), 2) if intervals else None
    luck_score = _luck_score(average_five_star_pity, rarity_counter[5], total)

    pool_stats = defaultdict(lambda: {"total": 0, "four_star": 0, "five_star": 0})
    for record in records:
        stat = pool_stats[record.pool_type]
        stat["total"] += 1
        if record.rarity == 4:
            stat["four_star"] += 1
        if record.rarity == 5:
            stat["five_star"] += 1

    return {
        "account_id": account.id,
        "total_pulls": total,
        "rarity": {
            "three_star": rarity_counter[3],
            "four_star": rarity_counter[4],
            "five_star": rarity_counter[5],
        },
        "five_star_rate": round(rarity_counter[5] / total * 100, 2) if total else 0,
        "four_star_rate": round(rarity_counter[4] / total * 100, 2) if total else 0,
        "average_five_star_pity": average_five_star_pity,
        "pulls_since_last_five": pulls_since_last_five,
        "pity_progress": min(round(pulls_since_last_five / FIVE_STAR_HARD_PITY * 100, 2), 100),
        "soft_pity_reached": pulls_since_last_five >= FIVE_STAR_SOFT_PITY,
        "luck_score": luck_score,
        "luck_label": _luck_label(luck_score),
        "pool_counts": dict(pool_counter),
        "pool_stats": {pool: dict(stats) for pool, stats in pool_stats.items()},
        "recent_five_stars": [
            {
                "item_name": record.item_name,
                "pool_type": record.pool_type,
                "pulled_at": record.pulled_at,
                "pull_index": record.pull_index,
            }
            for record in records
            if record.rarity == 5
        ][-10:],
    }


def _luck_score(average_five_star_pity, five_star_count, total):
    if total == 0:
        return 0
    if five_star_count == 0:
        return max(0, 45 - total / 2)
    expected = 62
    pity_score = max(0, min(100, 100 - ((average_five_star_pity or expected) - 35) * 1.8))
    rate_score = min(100, five_star_count / max(total, 1) / 0.018 * 60)
    return round(pity_score * 0.65 + rate_score * 0.35, 1)


def _luck_label(score):
    if score >= 85:
        return "欧皇"
    if score >= 70:
        return "偏欧"
    if score >= 50:
        return "普通"
    if score >= 30:
        return "偏非"
    return "非酋"


def fetch_wuwa_gacha_records(record_url):
    params = _parse_wuwa_record_url(record_url)
    endpoint = _select_wuwa_endpoint(params["playerId"])
    payload = {
        "playerId": params["playerId"],
        "serverId": params["serverId"],
        "cardPoolId": params["cardPoolId"],
        "cardPoolType": params["cardPoolType"],
        "languageCode": params["languageCode"],
        "recordId": params["recordId"],
    }

    request = Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "wuwa-gacha-analysis/0.1",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=12) as response:
            body = response.read().decode("utf-8")
    except HTTPError as exc:
        raise serializers.ValidationError(f"鸣潮接口返回 HTTP {exc.code}") from exc
    except URLError as exc:
        raise serializers.ValidationError(f"无法连接鸣潮抽卡记录接口：{exc.reason}") from exc
    except TimeoutError as exc:
        raise serializers.ValidationError("连接鸣潮抽卡记录接口超时") from exc

    try:
        data = json.loads(body)
    except json.JSONDecodeError as exc:
        raise serializers.ValidationError("鸣潮接口返回的不是有效 JSON") from exc

    if data.get("code") not in (0, "0", None):
        message = data.get("message") or data.get("msg") or "鸣潮接口返回错误"
        raise serializers.ValidationError(message)

    rows = _extract_wuwa_rows(data)
    return [_normalize_wuwa_row(row, params["cardPoolType"], index) for index, row in enumerate(rows, start=1)]


def import_normalized_records(account, records):
    created = 0
    skipped = 0
    next_pull_index = _next_pull_index(account)

    for item in sorted(records, key=lambda record: record["pulled_at"]):
        external_id = item["external_id"]
        if account.records.filter(external_id=external_id).exists():
            skipped += 1
            continue
        account.records.create(
            pool_type=item["pool_type"],
            item_name=item["item_name"],
            rarity=item["rarity"],
            pulled_at=item["pulled_at"],
            pull_index=next_pull_index,
            external_id=external_id,
        )
        created += 1
        next_pull_index += 1

    return {"created": created, "skipped": skipped}


def _parse_wuwa_record_url(record_url):
    parsed = urlparse(record_url.strip())
    query = parsed.query
    if parsed.fragment and "?" in parsed.fragment:
        query = parsed.fragment.split("?", 1)[1]

    values = {key: items[0] for key, items in parse_qs(query).items() if items}
    params = {
        "playerId": values.get("player_id", ""),
        "serverId": values.get("svr_id", ""),
        "cardPoolId": values.get("resources_id") or values.get("gacha_id", ""),
        "cardPoolType": values.get("gacha_type", ""),
        "languageCode": values.get("lang") or "zh-Hans",
        "recordId": values.get("record_id", ""),
    }
    missing = [name for name, value in params.items() if not value and name != "languageCode"]
    if missing:
        raise serializers.ValidationError("抽卡记录链接缺少必要参数：" + "、".join(missing))
    return params


def _select_wuwa_endpoint(player_id):
    return WUWA_CN_GACHA_ENDPOINT if str(player_id).startswith("1") else WUWA_GLOBAL_GACHA_ENDPOINT


def _extract_wuwa_rows(payload):
    data = payload.get("data", [])
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("records", "list", "data"):
            value = data.get(key)
            if isinstance(value, list):
                return value
    raise serializers.ValidationError("鸣潮接口返回结构无法识别")


def _normalize_wuwa_row(row, card_pool_type, draw_number):
    pulled_at = _parse_wuwa_time(row.get("time") or row.get("drawTime") or row.get("createTime"))
    resource_id = str(row.get("resourceId") or row.get("resource_id") or "")
    item_name = row.get("name") or row.get("resourceName") or "未知物品"
    rarity = int(row.get("qualityLevel") or row.get("quality") or row.get("rarity") or 3)
    timestamp = int(pulled_at.timestamp())
    external_id = f"{str(card_pool_type).zfill(2)}{timestamp}{str(draw_number).zfill(4)}{resource_id}"

    return {
        "pool_type": WUWA_POOL_TYPE_MAP.get(str(card_pool_type), "other"),
        "item_name": item_name,
        "rarity": rarity,
        "pulled_at": pulled_at,
        "external_id": external_id,
    }


def _parse_wuwa_time(value):
    if not value:
        raise serializers.ValidationError("抽卡记录缺少时间字段")
    parsed = parse_datetime(str(value))
    if parsed is None:
        parsed = datetime.strptime(str(value), "%Y-%m-%d %H:%M:%S")
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed, timezone.get_current_timezone())
    return parsed


def _next_pull_index(account):
    latest = account.records.order_by("-pull_index").first()
    return latest.pull_index + 1 if latest else 1
