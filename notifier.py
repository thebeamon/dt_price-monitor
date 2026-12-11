import json
import urllib.request


def notify_feishu(webhook_url, text):
    if not webhook_url:
        return False, "未配置飞书 webhook（config.json 的 feishu_webhook 为空）"
    payload = {"msg_type": "text", "content": {"text": text}}
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = resp.read().decode("utf-8", "replace")
        return True, body
    except Exception as e:
        return False, "{}: {}".format(type(e).__name__, e)