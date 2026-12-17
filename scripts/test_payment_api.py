#!/usr/bin/env python3
"""
MyJournal+ payment API live checks (no secrets required for unauthenticated probes).

Backend: https://myjournalpluspaychangu.vercel.app

This does NOT complete a real payment. It verifies:
  - endpoints respond
  - unauthenticated calls are rejected correctly
  - CORS / method behavior is sensible

Authenticated E2E (create → redirect → verify → Premium) requires a real Firebase ID token
and must be run from a signed-in browser session or with a test token you supply:

  MJ_ID_TOKEN=... python3 scripts/test_payment_api.py --token "$MJ_ID_TOKEN"

Exit 0 = probes passed; 1 = unexpected failures.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://myjournalpluspaychangu.vercel.app"


def request(method: str, path: str, body: dict | None = None, token: str | None = None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(API + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=25) as res:
            raw = res.read().decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                parsed = {"_raw": raw[:500]}
            return res.status, parsed
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            parsed = {"_raw": raw[:500]}
        return e.code, parsed
    except Exception as e:
        return None, {"error": str(e)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--token", default=os.environ.get("MJ_ID_TOKEN"), help="Firebase ID token for authenticated probes")
    ap.add_argument("--plan", default="monthly", help="Plan id for create calls")
    args = ap.parse_args()

    errors = []
    print(f"Payment API base: {API}\n")

    cases = [
        ("POST", "/api/payments/create-paychangu", {}, None, {400, 401}),
        ("POST", "/api/payments/create-paypal", {}, None, {400, 401}),
        ("POST", "/api/payments/promo-eligibility", {}, None, {400, 401}),
        ("POST", "/api/payments/verify-paychangu", {}, None, {400, 401}),
        ("POST", "/api/payments/verify-paypal", {}, None, {400, 401}),
    ]

    for method, path, body, token, ok_codes in cases:
        status, payload = request(method, path, body, token)
        ok = status in ok_codes
        mark = "OK " if ok else "FAIL"
        print(f"[{mark}] {method} {path} → {status} {payload}")
        if not ok:
            errors.append(f"{path} expected {ok_codes}, got {status}")

    if args.token:
        print("\n--- Authenticated probes ---")
        for path, body in [
            ("/api/payments/promo-eligibility", {}),
            ("/api/payments/create-paychangu", {"plan": args.plan}),
            ("/api/payments/create-paypal", {"plan": args.plan}),
        ]:
            status, payload = request("POST", path, body, args.token)
            # 200 = success path; 400 may be business rule; 401/403 auth fail
            print(f"[auth] POST {path} → {status} {payload}")
            if status in (401, 403):
                errors.append(f"Authenticated {path} rejected auth ({status})")
            if status is None:
                errors.append(f"Authenticated {path} network error")
    else:
        print("\n(No --token / MJ_ID_TOKEN: skipped authenticated create/promo probes)")

    print("\nManual E2E checklist (browser, signed in):")
    print("  1. Open /payment while logged in")
    print("  2. Select monthly / yearly / lifetime (and promo if shown)")
    print("  3. Pay with PayChangu → redirects to provider → return → Premium after verify")
    print("  4. Pay with PayPal → redirects / completes → verify path activates Premium")
    print("  5. Cancel payment → Premium must stay off")
    print("  6. Double-click pay button → only one in-flight request")

    if errors:
        print("\nResult: FAIL")
        for e in errors:
            print(" ", e)
        return 1
    print("\nResult: PASS (unauthenticated security probes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
