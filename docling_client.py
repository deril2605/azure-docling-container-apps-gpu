import os
import time
import mimetypes

import requests


class DoclingClient:
    def __init__(self, base_url: str, timeout_s: int = 120) -> None:
        if not base_url:
            raise ValueError("base_url is required")
        self.base_url = base_url.rstrip("/")
        self.timeout_s = timeout_s

    def _url(self, path: str) -> str:
        if not path.startswith("/"):
            path = f"/{path}"
        return f"{self.base_url}{path}"

    def health(self) -> dict:
        r = requests.get(self._url("/"), timeout=self.timeout_s)
        r.raise_for_status()
        return r.json() if r.headers.get("content-type", "").startswith("application/json") else {"ok": True}

    def convert_from_url(self, source_url: str) -> dict:
        payload = {"sources": [{"kind": "http", "url": source_url}]}
        r = requests.post(self._url("/v1/convert/source"), json=payload, timeout=self.timeout_s)
        r.raise_for_status()
        return r.json()

    def convert_from_file(self, file_path: str, mime_type: str | None = None) -> dict:
        if not mime_type:
            mime_type = mimetypes.guess_type(file_path)[0] or "application/octet-stream"
        # File conversion can take longer than simple health/status calls.
        request_timeout = (30, max(self.timeout_s, 900))
        last_error = None

        for _ in range(3):
            try:
                with open(file_path, "rb") as f:
                    # Newer Docling Serve versions expect form field "files" (plural).
                    payload_primary = {"files": (os.path.basename(file_path), f, mime_type)}
                    r = requests.post(self._url("/v1/convert/file"), files=payload_primary, timeout=request_timeout)

                    # Backward-compatible fallback for deployments that still expect "file".
                    if r.status_code == 422:
                        f.seek(0)
                        payload_fallback = {"file": (os.path.basename(file_path), f, mime_type)}
                        r = requests.post(self._url("/v1/convert/file"), files=payload_fallback, timeout=request_timeout)
                break
            except requests.exceptions.ReadTimeout as err:
                last_error = err
                time.sleep(2)
        else:
            raise TimeoutError(
                "Timed out waiting for /v1/convert/file response after retries. "
                "Try a smaller file, increase timeout, or use an async job endpoint."
            ) from last_error

        if r.status_code >= 400:
            raise RuntimeError(f"Docling /v1/convert/file failed ({r.status_code}): {r.text[:2000]}")
        return r.json()

    def get_json(self, path_or_url: str) -> dict:
        if path_or_url.startswith("http://") or path_or_url.startswith("https://"):
            url = path_or_url
        else:
            url = self._url(path_or_url)
        r = requests.get(url, timeout=self.timeout_s)
        r.raise_for_status()
        return r.json()

    def wait_for_completion(
        self,
        submit_response: dict,
        poll_interval_s: float = 2.0,
        poll_timeout_s: int = 600,
    ) -> dict:
        # Handle synchronous responses.
        status = str(submit_response.get("status", "")).lower()
        if status in {"success", "completed", "done"} or submit_response.get("document"):
            return submit_response

        # Try to discover where to poll for async responses.
        poll_target = self._extract_poll_target(submit_response)
        if not poll_target:
            return submit_response

        deadline = time.time() + poll_timeout_s
        while time.time() < deadline:
            job = self.get_json(poll_target)
            job_status = str(job.get("status", "")).lower()
            if job_status in {"success", "completed", "done"}:
                return job
            if job_status in {"failed", "error"}:
                raise RuntimeError(f"Docling job failed: {job}")
            time.sleep(poll_interval_s)

        raise TimeoutError(f"Timed out waiting for Docling job: {poll_target}")

    def convert_file_and_wait(self, file_path: str, poll_timeout_s: int = 600) -> dict:
        submitted = self.convert_from_file(file_path=file_path)
        return self.wait_for_completion(submitted, poll_timeout_s=poll_timeout_s)

    def convert_url_and_wait(self, source_url: str, poll_timeout_s: int = 600) -> dict:
        submitted = self.convert_from_url(source_url=source_url)
        return self.wait_for_completion(submitted, poll_timeout_s=poll_timeout_s)

    @staticmethod
    def _extract_poll_target(data: dict) -> str | None:
        for key in ("status_url", "job_url", "result_url", "output_url", "location", "url"):
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()

        for key in ("job_id", "id"):
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                return f"/v1/jobs/{value.strip()}"

        return None
