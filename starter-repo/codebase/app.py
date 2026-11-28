"""Điểm khởi chạy bản chạy thử 'Status: Still Alive' — Nhóm D.O.C · Track B.

Chạy bằng:
    python run.py                 → Mở Game Web 2D 'Phòng Bé Capy Đang Cố Sống' tại http://127.0.0.1:8000
    python codebase/app.py --cli  → Chạy chế độ dòng lệnh tối thiểu (CLI)
"""
import os
import sys

for _stream in (sys.stdout, sys.stderr, sys.stdin):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _where(e):
    import traceback
    path = getattr(e, "filename", None) or (traceback.extract_tb(e.__traceback__)[-1].filename if e.__traceback__ else "")
    if not path:
        return "codebase/"
    p = os.path.abspath(path)
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.relpath(p, base).replace(os.sep, "/") if p.startswith(base) else path


def run_cli() -> int:
    try:
        import tracing
        from agent import answer
    except Exception as e:
        print("Không nạp được codebase/ — lỗi ở %s: %s: %s" % (_where(e), type(e).__name__, e))
        print("Sửa lỗi rồi chạy lại. Cách nối model: docs/connect-model.md")
        return 1
    print("Bản chạy thử CLI — gõ đầu vào rồi Enter. Thoát: Ctrl+C (hoặc Enter 2 lần với dòng trống).")
    blank = 0
    while True:
        try:
            text = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not text:
            blank += 1
            if blank >= 2:
                return 0
            continue
        blank = 0
        tracing.begin("app")
        try:
            result = answer(text)
        except NotImplementedError as e:
            tracing.end()
            print("Chưa nối model: %s" % e)
            return 1
        except Exception as e:
            tracing.end()
            print("[lỗi] %s: %s" % (type(e).__name__, e))
            continue
        s, _ = tracing.end()
        print(result.get("output", "") if isinstance(result, dict) else result)
        print("   (model: %s · gọi model %d lần · công cụ %d lần · token vào %d / ra %d)"
              % (", ".join(s["models"]) or "—", s["model_calls"], s["tool_calls"], s["tokens_in"], s["tokens_out"]))


def main() -> int:
    if "--cli" in sys.argv:
        return run_cli()
    try:
        import web_server
    except Exception as e:
        print("Không nạp được web_server — lỗi ở %s: %s: %s" % (_where(e), type(e).__name__, e))
        return 1
    no_open = "--no-browser" in sys.argv
    return web_server.serve(port=8000, open_browser=not no_open)


if __name__ == "__main__":
    sys.exit(main())
