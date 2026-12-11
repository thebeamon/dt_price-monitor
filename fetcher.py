import json
import urllib.request
import urllib.error

API_URL = "https://ebeikeapi.ebeck.cn/api/v2/bargain/getBargainGoodsInfo"

HEADERS = {
    "user-agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36 "
        "MicroMessenger/7.0.20.1781(0x6700143B) NetType/WIFI "
        "MiniProgramEnv/Windows WindowsWechat/WMPF WindowsWechat(0x63090a13) "
        "UnifiedPCWindowsWechat(0xf2542035) XWEB/26134"
    ),
    "xweb_xhr": "1",
    "content-type": "application/json",
    "accept": "*/*",
    "referer": "https://servicewechat.com/wx51a2021dd921f747/304/page-frame.html",
    "accept-language": "zh-CN,zh;q=0.9",
    "accept-encoding": "identity",
}


class FetchError(Exception):
    pass


def fetch_goods_info(cfg):
    token = str(cfg.get("token", "")).strip()
    goods_id = str(cfg.get("goods_id", "")).strip()
    if not token:
        raise FetchError("config.json 里的 token 为空，请填入有效登录 token")
    if not goods_id:
        raise FetchError("config.json 里的 goods_id 为空")
    body = {
        "version": str(cfg.get("version", "251")),
        "client": str(cfg.get("client", "wxmp")),
        "token": token,
        "goods_id": goods_id,
        "latitude": cfg.get("latitude", 22.553289),
        "longitude": cfg.get("longitude", 113.88308),
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers=HEADERS,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=cfg.get("timeout_seconds", 20)) as resp:
            text = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:200]
        raise FetchError("HTTP {}: {}".format(e.code, detail))
    except Exception as e:
        raise FetchError("网络错误: {}: {}".format(type(e).__name__, e))
    try:
        payload = json.loads(text)
    except Exception:
        raise FetchError("响应不是合法 JSON")
    if payload.get("status") != "ok" or payload.get("code") != "success":
        raise FetchError(
            "接口返回异常(可能 token 失效): status={} code={} msg={}".format(
                payload.get("status"), payload.get("code"), payload.get("msg")
            )
        )
    return payload.get("data") or {}


def compute_current_price(info):
    origin = info.get("origin_price")
    grade = info.get("already_grade_amount")
    if not isinstance(origin, (int, float)) or not isinstance(grade, (int, float)):
        raise FetchError("响应缺少价格字段 origin_price / already_grade_amount")
    return round((origin - grade) / 100, 2)


def get_price(cfg):
    info = fetch_goods_info(cfg)
    price = compute_current_price(info)
    return {
        "price": price,
        "origin_price": info.get("origin_price"),
        "already_grade_amount": info.get("already_grade_amount"),
        "refer_price": info.get("refer_price"),
        "least_price": info.get("least_price"),
        "goods_name": info.get("goods_name"),
        "status": info.get("status"),
        "stock_num": info.get("stock_num"),
    }