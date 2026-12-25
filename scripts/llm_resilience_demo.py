"""Offline resilience demonstration; does not call Groq."""
from backend.app.services.llm_resilience import invoke_with_resilience


def main():
    attempts = []
    class TemporaryError(Exception):
        status_code = 429
    def call():
        attempts.append(1)
        if len(attempts) == 1:
            raise TemporaryError("simulated rate limit")
        return "recovered"
    result = invoke_with_resilience(call, sleep=lambda seconds: None, jitter=lambda: 0)
    print({"result": result, "attempts": len(attempts), "mode": "offline simulation"})


if __name__ == "__main__":
    main()
