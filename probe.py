import json
import os
import sys
import urllib.request
import urllib.error

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

URL = "https://ebeikeapi.ebeck.cn/api/v2/bargain/getBargainGoodsInfo"
TOKEN = os.environ.get("DT_TOKEN", "")
GOODS_ID = os.environ.get("DT_GOODS_ID", "1057199")

if not TOKEN:
    print("[ERROR] 环境变量 DT_TOKEN 为空，请通过 DT_TOKEN=xxx 运行")
    sys.exit(1)

headers = {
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

body = {
    "version": "251",
    "client": "wxmp",
    "token": TOKEN,
    "goods_id": GOODS_ID,
    "latitude": 22.553289,
    "longitude": 113.88308,
}

req = urllib.request.Request(
    URL, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST"
)

try:
    with urllib.request.urlopen(req, timeout=20) as resp:
        text = resp.read().decode("utf-8", "replace")
        print("HTTP", resp.status)
        data = json.loads(text)
        print("status:", data.get("status"), "| code:", data.get("code"), "| msg:", data.get("msg"))
        d = data.get("data") or {}
        origin = d.get("origin_price")
        grade = d.get("already_grade_amount")
        refer = d.get("refer_price")
        least = d.get("least_price")
        print("goods_id:", d.get("id"), "| goods_name:", d.get("goods_name"))
        print("origin_price:", origin, "| already_grade_amount:", grade,
              "| refer_price:", refer, "| least_price:", least)
        if isinstance(origin, (int, float)) and isinstance(grade, (int, float)):
            print("current_price(CNY):", (origin - grade) / 100)
        else:
            print("current_price: N/A (fields missing)")
except urllib.error.HTTPError as e:
    print("HTTPError", e.code)
    print(e.read().decode("utf-8", "replace"))
except Exception as e:
    print("ERROR", type(e).__name__, e)