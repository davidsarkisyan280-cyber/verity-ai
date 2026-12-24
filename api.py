import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler

APIDOT_URL = "https://api.apidot.ai"
DEFAULT_MODEL = "seedance-2-fast"

ALLOWED_MODELS = {
    "seedance-2-fast",
    "seedance-2",
}

ASPECT_RATIOS = {
    "16:9", "9:16", "1:1",
    "4:3", "3:4", "21:9"
}


class handler(BaseHTTPRequestHandler):

    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_json(200, {"success": True})

    def api_request(self, method, endpoint, payload=None):
        api_key = os.environ.get("APIDOT_API_KEY")

        if not api_key:
            return 500, {
                "success": False,
                "error": "APIDOT_API_KEY is not configured on Vercel."
            }

        data = None

        if payload is not None:
            data = json.dumps(payload).encode("utf-8")

        request = urllib.request.Request(
            APIDOT_URL + endpoint,
            data=data,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json"
            },
            method=method
        )

        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                result = json.loads(response.read().decode("utf-8"))
                return response.status, result

        except urllib.error.HTTPError as error:
            try:
                result = json.loads(error.read().decode("utf-8"))
            except Exception:
                result = {"error": "APIDot request failed"}

            return error.code, result

        except Exception:
            return 502, {
                "success": False,
                "error": "Could not connect to APIDot."
            }

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))

            if length <= 0 or length > 100000:
                return self.send_json(400, {
                    "success": False,
                    "error": "Invalid request size."
                })

            body = json.loads(self.rfile.read(length))

            prompt = body.get("prompt", "").strip()
            model = body.get("model", DEFAULT_MODEL)
            duration = body.get("duration", 5)
            aspect_ratio = body.get("aspect_ratio", "16:9")
            resolution = body.get("resolution", "720p")
            generate_audio = body.get("generate_audio", True)

            if not prompt:
                return self.send_json(400, {
                    "success": False,
                    "error": "Prompt is required."
                })

            if len(prompt) > 10000:
                return self.send_json(400, {
                    "success": False,
                    "error": "Prompt is too long."
                })

            if model not in ALLOWED_MODELS:
                return self.send_json(400, {
                    "success": False,
                    "error": "Unsupported model."
                })

            if type(duration) is not int or not 4 <= duration <= 15:
                return self.send_json(400, {
                    "success": False,
                    "error": "Duration must be between 4 and 15 seconds."
                })

            if aspect_ratio not in ASPECT_RATIOS:
                return self.send_json(400, {
                    "success": False,
                    "error": "Unsupported aspect ratio."
                })

            allowed_resolutions = (
                {"480p", "720p"}
                if model == "seedance-2-fast"
                else {"480p", "720p", "1080p"}
            )

            if resolution not in allowed_resolutions:
                return self.send_json(400, {
                    "success": False,
                    "error": "Unsupported resolution for this model."
                })

            if type(generate_audio) is not bool:
                return self.send_json(400, {
                    "success": False,
                    "error": "generate_audio must be boolean."
                })

            video_input = {
                "prompt": prompt,
                "duration": duration,
                "aspect_ratio": aspect_ratio,
                "resolution": resolution,
                "generate_audio": generate_audio
            }

            image_urls = body.get("image_urls", [])

            if image_urls:
                if (
                    not isinstance(image_urls, list)
                    or len(image_urls) > 2
                    or not all(
                        isinstance(url, str)
                        and url.startswith(("https://", "http://"))
                        for url in image_urls
                    )
                ):
                    return self.send_json(400, {
                        "success": False,
                        "error": "image_urls must contain up to 2 valid URLs."
                    })

                video_input["image_urls"] = image_urls

            payload = {
                "model": model,
                "input": video_input
            }

            status, result = self.api_request(
                "POST",
                "/api/generate/submit",
                payload
            )

            return self.send_json(status, result)

        except Exception:
            return self.send_json(400, {
                "success": False,
                "error": "Invalid JSON request."
            })

    def do_GET(self):
        query = urllib.parse.urlparse(self.path).query
        params = urllib.parse.parse_qs(query)

        task_id = params.get("task_id", [""])[0]

        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,200}", task_id):
            return self.send_json(400, {
                "success": False,
                "error": "A valid task_id is required."
            })

        status, result = self.api_request(
            "GET",
            "/api/generate/status/" + urllib.parse.quote(task_id, safe="")
        )

        return self.send_json(status, result)