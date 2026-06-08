"""Zalo Official Account client and Vietnamese caption helper."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

try:
    import requests
except Exception:  # pragma: no cover - optional dependency guard
    requests = None  # type: ignore[assignment]


API_BASE = "https://openapi.zalo.me/v3.0/oa"


@dataclass
class ZaloOAClient:
    access_token: str
    app_id: str = ""

    def is_configured(self) -> bool:
        return bool(self.access_token and self.app_id)

    def _get_session(self):
        if requests is None:
            raise RuntimeError("requests is required for Zalo OA transport")
        session = requests.Session()
        session.headers.update({"access_token": self.access_token})
        return session

    def send_message(self, user_id: str, text: str) -> dict[str, Any]:
        payload = {"recipient": {"user_id": user_id}, "message": {"text": text}}
        resp = self._get_session().post(f"{API_BASE}/message", json=payload)
        resp.raise_for_status()
        return resp.json()

    def broadcast(self, text: str) -> dict[str, Any]:
        payload = {"message": {"text": text}}
        resp = self._get_session().post(f"{API_BASE}/broadcast/message", json=payload)
        resp.raise_for_status()
        return resp.json()

    def get_followers(self, offset: int = 0, count: int = 50) -> dict[str, Any]:
        params = {"data": json.dumps({"offset": offset, "count": count}, separators=(",", ":"))}
        resp = self._get_session().get(f"{API_BASE}/getfollowers", params=params)
        resp.raise_for_status()
        return resp.json()

    def post_article(self, title: str, content: str, cover_image: str = "") -> dict[str, Any]:
        payload = {
            "title": title,
            "content": content,
            "cover": cover_image,
            "description": content[:100],
        }
        resp = self._get_session().post(f"{API_BASE}/article/create", json=payload)
        resp.raise_for_status()
        return resp.json()


def generate_vn_caption(product: str, tone: str = "than_thien") -> str:
    if tone == "chuyen_nghiep":
        return f"{product}\n• Giải pháp phù hợp cho doanh nghiệp Việt\n• Tối ưu chi phí và vận hành"
    if tone == "vui_ve":
        return f"{product} đang lên sóng rồi đây! Ghé xem ngay để không bỏ lỡ ưu đãi hôm nay."
    return f"🌟 {product} dành cho bạn đây! Nhắn tin cho shop để được tư vấn nhanh 📱"
