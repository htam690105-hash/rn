"""Chạy Trợ lý AI trực tiếp trong Terminal."""

from pipeline import run_assistant


def main() -> None:
    print("=== Tro ly AI (gõ 'exit' để thoát) ===")
    while True:
        try:
            user_input = input("\nBạn: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nTạm biệt!")
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit", "thoat"}:
            print("Tạm biệt!")
            break

        try:
            result = run_assistant(user_input, use_web_search=True)
            if result.search_query:
                print(f"[Tìm kiếm: {result.search_query}]")
            print(f"\nAI: {result.answer}")
            if result.sources:
                print("\nNguồn tham khảo:")
                for idx, src in enumerate(result.sources, start=1):
                    print(f"  {idx}. {src.title} - {src.url}")
        except Exception as exc:
            print(f"Lỗi: {exc}")


if __name__ == "__main__":
    main()
