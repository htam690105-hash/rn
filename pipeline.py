"""Pipeline AI độc lập thay thế workflow Coze (AI + internet).

Luồng xử lý:
1. Nhận câu hỏi người dùng (USER_INPUT).
2. Dùng LLM trích xuất từ khóa tìm kiếm (tương đương LLM_1 + get_seo_keywords).
3. Tìm kiếm thông tin trên web bằng DuckDuckGo (tương đương googleWebSearch).
4. Tổng hợp và trả lời trực tiếp bằng tiếng Việt (tương đương LLM_2 + LLM_3).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

import httpx
from dotenv import load_dotenv

try:
    from duckduckgo_search import DDGS
except ImportError:
    DDGS = None  # type: ignore[assignment]

load_dotenv()


@dataclass
class SearchItem:
    title: str
    url: str
    snippet: str


@dataclass
class AssistantResult:
    answer: str
    search_query: str
    sources: list[SearchItem] = field(default_factory=list)


def _get_config() -> dict[str, Any]:
    return {
        "provider": os.getenv("LLM_PROVIDER", "gemini").strip().lower(),
        "gemini_api_key": os.getenv("GEMINI_API_KEY", "").strip(),
        "gemini_model": os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip(),
        "openai_api_key": os.getenv("OPENAI_API_KEY", "").strip(),
        "openai_base_url": os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
        "openai_model": os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip(),
        "max_results": int(os.getenv("SEARCH_MAX_RESULTS", "5")),
    }


def call_llm(system_prompt: str, user_prompt: str, temperature: float = 0.4) -> str:
    """Gọi LLM qua Gemini API hoặc OpenAI-compatible API."""
    cfg = _get_config()
    provider = cfg["provider"]

    if provider == "gemini":
        api_key = cfg["gemini_api_key"]
        if not api_key or api_key == "your_gemini_api_key_here":
            raise RuntimeError(
                "Chưa cấu hình GEMINI_API_KEY trong file .env. "
                "Hãy sao chép .env.example thành .env và điền API key."
            )
        model = cfg["gemini_model"]
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}"
        )
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": temperature},
        }
        with httpx.Client(timeout=45.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
        candidates = data.get("candidates") or []
        if not candidates:
            raise RuntimeError("Gemini không trả về nội dung nào.")
        parts = candidates[0].get("content", {}).get("parts") or []
        return "".join(part.get("text", "") for part in parts).strip()

    if provider == "openai":
        api_key = cfg["openai_api_key"]
        if not api_key or api_key == "your_openai_api_key_here":
            raise RuntimeError(
                "Chưa cấu hình OPENAI_API_KEY trong file .env. "
                "Hãy sao chép .env.example thành .env và điền API key."
            )
        url = f"{cfg['openai_base_url']}/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": cfg["openai_model"],
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        with httpx.Client(timeout=45.0) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError("API không trả về câu trả lời nào.")
        return (choices[0].get("message", {}).get("content") or "").strip()

    raise ValueError(f"LLM_PROVIDER không hợp lệ: {provider}. Chỉ hỗ trợ 'gemini' hoặc 'openai'.")


def extract_search_query(user_input: str) -> str:
    """Bước 1: Trích xuất truy vấn tìm kiếm ngắn gọn từ câu hỏi của người dùng."""
    system_prompt = (
        "Bạn là bộ trích xuất từ khóa tìm kiếm. "
        "Hãy chuyển câu hỏi của người dùng thành 1 cụm từ khóa ngắn gọn (3-8 từ) "
        "tối ưu để tìm trên Google/DuckDuckGo. Chỉ trả về đúng cụm từ khóa, không giải thích."
    )
    query = call_llm(system_prompt, f"Câu hỏi: {user_input}", temperature=0.1)
    cleaned = query.strip().strip('"').strip("'").splitlines()[0].strip()
    return cleaned or user_input.strip()


def search_web(query: str, max_results: int | None = None) -> list[SearchItem]:
    """Bước 2: Tìm kiếm web miễn phí bằng DuckDuckGo."""
    if DDGS is None:
        return []
    limit = max_results or _get_config()["max_results"]
    results: list[SearchItem] = []
    try:
        with DDGS() as ddgs:
            for item in ddgs.text(query, region="vn-vi", max_results=limit):
                title = (item.get("title") or "").strip()
                href = (item.get("href") or "").strip()
                body = (item.get("body") or "").strip()
                if title and body:
                    results.append(SearchItem(title=title, url=href, snippet=body))
    except Exception:
        return []
    return results


def format_sources(sources: list[SearchItem]) -> str:
    if not sources:
        return "Không có kết quả tìm kiếm web."
    lines = []
    for idx, item in enumerate(sources, start=1):
        lines.append(f"[{idx}] {item.title}\nURL: {item.url}\nNội dung: {item.snippet}")
    return "\n\n".join(lines)


def generate_answer(user_input: str, sources: list[SearchItem]) -> str:
    """Bước 3: Tổng hợp dữ liệu tìm kiếm và trả lời trực tiếp bằng tiếng Việt."""
    system_prompt = (
        "Bạn là trợ lý AI hữu ích. Hãy dựa vào câu hỏi và thông tin tìm kiếm được "
        "để trình bày câu trả lời hoàn chỉnh, chính xác, rõ ràng, dễ hiểu bằng tiếng Việt. "
        "Trả lời trực tiếp vào nội dung câu hỏi, tuyệt đối không trả lời chung chung kiểu "
        "'Tôi có thể giúp gì cho bạn?'."
    )
    context = format_sources(sources)
    user_prompt = (
        f"Câu hỏi của người dùng:\n{user_input}\n\n"
        f"Thông tin tìm kiếm web:\n{context}\n\n"
        "Hãy trả lời trực tiếp, súc tích và mạch lạc bằng tiếng Việt."
    )
    return call_llm(system_prompt, user_prompt, temperature=0.4)


def run_assistant(user_input: str, use_web_search: bool = True) -> AssistantResult:
    """Chạy toàn bộ pipeline Trợ lý AI."""
    cleaned = user_input.strip()
    if not cleaned:
        raise ValueError("Vui lòng nhập câu hỏi.")

    search_query = ""
    sources: list[SearchItem] = []

    if use_web_search:
        search_query = extract_search_query(cleaned)
        sources = search_web(search_query)

    answer = generate_answer(cleaned, sources)
    return AssistantResult(answer=answer, search_query=search_query, sources=sources)
