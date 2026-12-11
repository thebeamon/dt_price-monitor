import json
import urllib.request
import urllib.error

import fetcher


def call(body, label):
    req = urllib.request.Request(
        fetcher.API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers=fetcher.HEADERS,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            text = r.read().decode("utf-8", "replace")
        print("[{}] -> {}".format(label, text[:300]))
    except urllib.error.HTTPError as e:
        print("[{}] HTTP {}: {}".format(label, e.code, e.read().decode("utf-8", "replace")[:300]))
    except Exception as e:
        print("[{}] ERROR {}: {}".format(label, type(e).__name__, e))


base = {
    "version": "251",
    "client": "wxmp",
    "goods_id": "1057199",
    "latitude": 22.553289,
    "longitude": 113.88308,
}

call(dict(base), "no_token_field")
call(dict(base, token=""), "empty_token")
call(dict(base, token="00000000000000000000000000000000"), "fake_token")