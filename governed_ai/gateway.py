"""Send one synthetic model request to the Snowflake Cortex AI Gateway."""

import argparse
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

DEMO_PROMPT = "Turn this into a checklist: Check the source file in S3, then inspect ingestion job logs."
ACCOUNT_IDENTIFIER = re.compile(r"[a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)*")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request_for(account, token, model):
    host = account.replace("_", "-").lower()
    if not ACCOUNT_IDENTIFIER.fullmatch(host):
        raise ValueError("Provide a Snowflake account identifier without a URL.")
    data = {
        "model": model, "messages": [{"role": "user", "content": DEMO_PROMPT}],
        "stream": False,
    }
    return Request(
        f"https://{host}.snowflakecomputing.com/api/v2/aigateways/SNOWFLAKE/v1/chat/completions",
        data=json.dumps(data).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}", "Content-Type": "application/json",
            "X-Snowflake-Authorization-Token-Type": "PROGRAMMATIC_ACCESS_TOKEN",
        },
        method="POST",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--account", required=True, help="Snowflake organization-account identifier")
    parser.add_argument("--model", required=True, help="An approved Chat Completions-compatible model")
    parser.add_argument("--dry-run", action="store_true", help="Print the destination and model locally")
    args = parser.parse_args()
    token = os.environ.get("SNOWFLAKE_GATEWAY_PAT", "")
    if not args.dry_run and not token:
        parser.exit(2, "Set SNOWFLAKE_GATEWAY_PAT locally before calling Snowflake.\n")
    try:
        request = request_for(args.account, token, args.model)
        if args.dry_run:
            print(f"POST {urlsplit(request.full_url).netloc}{urlsplit(request.full_url).path}")
            print(f"Model: {args.model}")
            return 0
        with build_opener(NoRedirect()).open(request, timeout=45) as response:
            payload = json.load(response)
        print(json.dumps({
            "id": payload.get("id"),
            "model": payload.get("model"),
            "usage": payload.get("usage"),
            "answer": payload["choices"][0]["message"]["content"],
        }, indent=2))
    except HTTPError as exc:
        parser.exit(1, f"Gateway returned HTTP {exc.code}. Review the caller role and gateway trace.\n")
    except (ValueError, URLError, TimeoutError, KeyError, IndexError) as exc:
        parser.exit(1, f"Gateway request could not complete ({type(exc).__name__}).\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
