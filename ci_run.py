import json
import os
import sys
from datetime import datetime
from pathlib import Path

from fetcher import get_price, FetchError
from notifier import notify_feishu

STATE_PATH = Path(__file__).resolve().parent / "state.json"


def load_state():
    try:
        with open(STATE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(state):
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def main():
    token = os.environ.get("DT_TOKEN", "").strip()
    goods_id = os.environ.get("DT_GOODS_ID", "").strip()
    webhook = os.environ.get("FEISHU_WEBHOOK", "").strip()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if not token or not goods_id:
        print("缺少 secrets：DT_TOKEN / DT_GOODS_ID")
        return 1

    cfg = {
        "token": token,
        "goods_id": goods_id,
        "latitude": 22.553289,
        "longitude": 113.88308,
        "timeout_seconds": 30,
    }

    state = load_state()
    changed = False

    try:
        result = get_price(cfg)
    except FetchError as e:
        msg = str(e)
        print("采集失败:", msg)
        if not state.get("error_notified", False):
            is_token = ("9999" in msg) or ("登录失败" in msg) or ("token" in msg.lower())
            if is_token:
                text = (
                    "DT生活监控：token 已失效（登录失败）\n时间：{}\n"
                    "处理：请在微信重新抓包获取新 token，更新仓库 Secret 的 DT_TOKEN 即可恢复。"
                ).format(now)
            else:
                text = (
                    "DT生活监控：采集异常\n时间：{}\n详情：{}\n"
                    "将自动重试；若持续异常请检查网络或接口。"
                ).format(now, msg)
            ok, resp = notify_feishu(webhook, text)
            print("告警发送:", ok, resp)
            state["error_notified"] = True
            state["last_error"] = msg
            changed = True
        else:
            print("此前已告警，静默重试")
        if changed:
            save_state(state)
        return 0

    price = result["price"]
    last = state.get("last_price")
    print("采集成功 当前价:", price, "商品:", result.get("goods_name", ""))

    if state.get("error_notified", False) or state.get("last_error"):
        state["error_notified"] = False
        state.pop("last_error", None)
        changed = True
        print("采集恢复正常")

    if last is None:
        state["last_price"] = price
        state["goods_name"] = result.get("goods_name", "")
        state["updated_at"] = now
        changed = True
        print("首次记录基准价:", price)
    elif round(float(last), 2) == round(price, 2):
        print("价格未变:", price)
    else:
        change = price - float(last)
        direction = "上涨" if change > 0 else "下跌"
        text = (
            "DT生活 价格{}提醒\n商品：{}\n{} → {} 元（{:+.2f}）\n时间：{}"
        ).format(
            direction, result.get("goods_name", ""),
            float(last), price, change, now,
        )
        ok, resp = notify_feishu(webhook, text)
        print("价格变化，通知:", ok, resp)
        state["last_price"] = price
        state["goods_name"] = result.get("goods_name", "")
        state["updated_at"] = now
        changed = True

    if changed:
        save_state(state)
        print("state 已更新")
    else:
        print("state 无变化")
    return 0


if __name__ == "__main__":
    sys.exit(main())