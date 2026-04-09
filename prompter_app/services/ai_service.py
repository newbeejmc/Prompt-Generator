import json
import time
from typing import Any

import requests


class AIService:
    def __init__(self, base_url: str, api_key: str, model: str, timeout: int = 60) -> None:
        self.base_url = self._normalize_base_url(base_url)
        self.api_key = api_key.strip()
        self.model = model.strip()
        self.timeout = timeout

    def is_ready(self) -> bool:
        return bool(self.base_url and self.api_key and self.model)

    def test_connection(self) -> tuple[bool, str]:
        if not self.is_ready():
            return False, "请填写 Base URL / Model / API Key"
        try:
            payload = {
                "model": self.model,
                "messages": [{"role": "user", "content": "ping"}],
                "max_tokens": 8,
                "temperature": 0,
            }
            response = self._post_chat(payload)
            return True, f"连接成功：{response[:40] or 'ok'}"
        except Exception as exc:
            return False, f"连接失败：{exc}"

    def chat(self, messages: list[dict[str, str]], temperature: float = 0.3) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        return self._post_chat(payload)

    def _post_chat(self, payload: dict[str, Any]) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        endpoints = self._candidate_endpoints()
        last_error: Exception | None = None
        resp: requests.Response | None = None
        endpoint = endpoints[0]

        auth_errors: list[tuple[str, int, str]] = []
        for idx, endpoint in enumerate(endpoints):
            try:
                for attempt in range(2):
                    try:
                        resp = requests.post(endpoint, headers=headers, json=payload, timeout=self.timeout)
                        break
                    except (requests.ReadTimeout, requests.ConnectTimeout, requests.Timeout) as exc:
                        last_error = exc
                        if attempt == 1:
                            raise
                        time.sleep(1.2)

                if resp is None:
                    continue

                if resp.status_code in {401, 404, 405} and idx < len(endpoints) - 1:
                    auth_errors.append((endpoint, resp.status_code, resp.text[:200]))
                    continue
                if resp.status_code == 529:
                    raise RuntimeError("服务繁忙(HTTP 529)，请稍后重试，或切换模型/服务商。")
                if resp.status_code == 401:
                    details = ""
                    if auth_errors:
                        tried = " | ".join([f"{c}:{u}" for u, c, _ in auth_errors] + [f"401:{endpoint}"])
                        details = f" 已尝试端点: {tried}"
                    raise RuntimeError(f"鉴权失败(401)，请检查 API Key / Base URL 是否匹配。{details}")
                if resp.status_code == 404:
                    raise RuntimeError(f"接口地址不存在(404): {endpoint}")
                if resp.status_code >= 500:
                    raise RuntimeError(f"服务端错误(HTTP {resp.status_code})，请稍后重试。")
                resp.raise_for_status()
                try:
                    data = self._parse_response_json(resp)
                    return self._extract_text(data)
                except RuntimeError as exc:
                    # Some vendors may return metadata-only payload on one endpoint.
                    # Try next endpoint before failing.
                    if idx < len(endpoints) - 1:
                        last_error = exc
                        continue
                    raise
            except (requests.ReadTimeout, requests.ConnectTimeout, requests.Timeout) as exc:
                last_error = exc
                continue

        if resp is None:
            raise RuntimeError(f"请求超时，请稍后重试。最后错误: {last_error}")
        if last_error:
            raise RuntimeError(str(last_error))
        raise RuntimeError("请求失败，未获取到可解析响应。")

    def _chat_endpoint(self) -> str:
        base = self.base_url.rstrip("/")
        return f"{base}/chat/completions"

    def _minimax_native_endpoint(self) -> str:
        base = self.base_url.rstrip("/")
        normalized = base.lower()
        if normalized.endswith("/v1"):
            return f"{base}/text/chatcompletion_v2"
        return f"{base}/v1/text/chatcompletion_v2"

    def _normalize_base_url(self, base_url: str) -> str:
        return base_url.strip().rstrip("/")

    def _candidate_endpoints(self) -> list[str]:
        if "minimax" in self.base_url.lower():
            return [self._minimax_native_endpoint(), self._chat_endpoint()]
        return [self._chat_endpoint()]

    def _parse_response_json(self, resp: requests.Response) -> dict[str, Any]:
        try:
            parsed = resp.json()
            if isinstance(parsed, dict):
                return parsed
        except ValueError:
            pass

        raw = (resp.text or "").strip()
        if not raw:
            raise RuntimeError("API 返回为空")

        # Handle SSE style: data: {...}
        sse_chunks: list[dict[str, Any]] = []
        for line in raw.splitlines():
            line = line.strip()
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if not payload or payload == "[DONE]":
                continue
            try:
                obj = json.loads(payload)
                if isinstance(obj, dict):
                    sse_chunks.append(obj)
            except ValueError:
                continue
        if sse_chunks:
            return sse_chunks[-1]

        # Handle concatenated JSON objects in one response body.
        decoder = json.JSONDecoder()
        idx = 0
        objs: list[dict[str, Any]] = []
        while idx < len(raw):
            while idx < len(raw) and raw[idx].isspace():
                idx += 1
            if idx >= len(raw):
                break
            try:
                obj, end = decoder.raw_decode(raw, idx)
            except ValueError:
                # Fallback: try each line as json object.
                break
            idx = end
            if isinstance(obj, dict):
                objs.append(obj)

        if objs:
            return objs[-1]

        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if isinstance(obj, dict):
                    return obj
            except ValueError:
                continue

        preview = raw[:300].replace("\n", "\\n")
        raise RuntimeError(f"无法解析 API 响应 JSON，响应片段: {preview}")

    def _extract_text(self, data: dict[str, Any]) -> str:
        base_resp = data.get("base_resp")
        if isinstance(base_resp, dict):
            code = base_resp.get("status_code")
            if code not in (None, 0):
                msg = base_resp.get("status_msg") or base_resp.get("status_message") or "unknown"
                raise RuntimeError(f"服务返回业务错误: code={code}, msg={msg}")

        choices = data.get("choices", [])
        if choices is None:
            # Provider returned metadata without completion content.
            err_msg = data.get("message") or data.get("msg") or data.get("error")
            if isinstance(err_msg, str) and err_msg.strip():
                raise RuntimeError(f"模型返回空内容: {err_msg.strip()}")
            raise RuntimeError("模型返回了空 choices（无文本内容）")
        if choices:
            first = choices[0]
            if isinstance(first, dict):
                message = first.get("message", {})
                if isinstance(message, dict):
                    content = message.get("content")
                    if isinstance(content, list):
                        parts = []
                        for block in content:
                            if isinstance(block, dict) and block.get("type") == "text":
                                parts.append(block.get("text", ""))
                        text = "\n".join(parts).strip()
                        if text:
                            return text
                    if isinstance(content, str) and content.strip():
                        return content.strip()

                    # MiniMax / reasoning style payloads may put text here.
                    reasoning = message.get("reasoning_content")
                    if isinstance(reasoning, str) and reasoning.strip():
                        return reasoning.strip()

                # choices exists but message has no readable text: treat as valid empty reply.
                return "(empty assistant reply)"

            # Non-standard schema: choices element is string/list/other object.
            if isinstance(first, str) and first.strip():
                return first.strip()
            if isinstance(first, list) and first:
                joined = " ".join(str(x) for x in first).strip()
                if joined:
                    return joined
            return str(first)[:200] or "(empty assistant reply)"

        for key in ("reply", "output_text", "text", "answer", "content"):
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()

        for parent_key in ("data", "result"):
            parent = data.get(parent_key)
            if isinstance(parent, dict):
                for key in ("reply", "output_text", "text", "answer", "content"):
                    value = parent.get(key)
                    if isinstance(value, str) and value.strip():
                        return value.strip()

        preview = json.dumps(data, ensure_ascii=False)[:300]
        raise RuntimeError(f"API 返回格式不兼容，响应片段: {preview}")
