"""Demo JSON agent logs without calling Groq or accessing datasets."""
import os
from backend.app.services.agent_observability import observe_agent


def main():
    os.environ["DATACREW_OBSERVABILITY"] = "1"
    def supervisor(state):
        return {"trace": ["supervisor"]}
    def validator(state):
        return {"validation": {"status": "verified"}}
    observe_agent("supervisor", supervisor)({"question": "sensitive example"})
    observe_agent("validator", validator)({"question": "sensitive example"})
    print("Demo completed. Check the two JSON agent_execution lines above.")


if __name__ == "__main__":
    main()
