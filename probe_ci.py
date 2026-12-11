import os
import sys

from fetcher import get_price, FetchError


def main():
    token = os.environ.get("DT_TOKEN", "").strip()
    goods_id = os.environ.get("DT_GOODS_ID", "").strip()
    if not token:
        print("缺少 secrets.DT_TOKEN，请在仓库 Settings → Secrets 中配置")
        return 1
    if not goods_id:
        print("缺少 secrets.DT_GOODS_ID，请在仓库 Settings → Secrets 中配置")
        return 1
    cfg = {
        "token": token,
        "goods_id": goods_id,
        "latitude": 22.553289,
        "longitude": 113.88308,
        "timeout_seconds": 30,
    }
    try:
        result = get_price(cfg)
    except FetchError as e:
        print("采集失败:", e)
        return 1
    print("采集成功")
    print("商品:", result["goods_name"])
    print("当前价:", result["price"])
    print(
        "原价:", result["origin_price"],
        "已砍:", result["already_grade_amount"],
        "门市价:", result["refer_price"],
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())