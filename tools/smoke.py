"""Exercise the built frontend and a measured mix in the inference API."""
import argparse
import json
from urllib.parse import urlparse
from urllib.request import Request, urlopen


def verify(base):
    if urlparse(base).scheme != "https" and urlparse(base).hostname not in {"127.0.0.1", "localhost"}:
        raise ValueError("Public smoke tests require HTTPS.")
    with urlopen(base + "/", timeout=60) as response:
        assert b"<title>MaterialMind" in response.read()
    with urlopen(base + "/api/health", timeout=15) as response:
        assert json.load(response)["status"] == "ok"
    with urlopen(base + "/api/sample", timeout=15) as response:
        sample = json.load(response)[0]
    request = Request(
        base + "/api/predict",
        data=json.dumps({"mixes": [sample["mix"]]}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=15) as response:
        result = json.load(response)["predictions"][0]
    low, high = result["interval_mpa"]
    assert low <= result["estimate_mpa"] <= high
    assert len(result["age_curve"]) >= 6
    print(f"Sample prediction {result['estimate_mpa']:.2f} MPa, recorded {sample['measured_mpa']:.2f} MPa")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    verify(parser.parse_args().url.rstrip("/"))
