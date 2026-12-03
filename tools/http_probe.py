"""Minimal HTTP diagnostic for the shared tool's own public test fixture."""
import json
import pathlib
import urllib.request

FIXTURE = "https://example.com/"

def probe():
    request = urllib.request.Request(FIXTURE, method="HEAD", headers={"User-Agent": "work-repo-http-probe/0.1"})
    with urllib.request.urlopen(request, timeout=15) as response:
        result = {
            "url": FIXTURE,
            "final_url": response.geturl(),
            "status": response.status,
            "content_type": response.headers.get("Content-Type"),
        }
    return result

if __name__ == "__main__":
    result = probe()
    output = json.dumps(result, ensure_ascii=True, sort_keys=True)
    print(output)
    pathlib.Path("result.json").write_text(output + "\n", encoding="utf-8")
    if result["status"] != 200:
        raise SystemExit(1)
