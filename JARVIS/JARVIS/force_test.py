from datetime import datetime

from action_executor import ActionExecutor
from device_manager import DeviceManager
from intent_parser import IntentParser
from memory import Memory
from scheduler import Scheduler


def main():
    print("[JARVIS] Force test")

    memory = Memory()
    device_manager = DeviceManager()
    parser = IntentParser()
    scheduler = Scheduler(speak_fn=lambda text: print(f"[SCHEDULER] {text}"))
    scheduler.start()

    executor = ActionExecutor(
        device_manager=device_manager,
        memory=memory,
        llm_fn=lambda text: f"LLM fallback: {text}",
        scheduler=scheduler,
    )
    scheduler.set_executor(executor)

    test_commands = [
        "what time is it",
        "make a note buy milk tomorrow",
        "set alarm in 10 minutes",
        "list alarms",
    ]

    for command_text in test_commands:
        print(f"\n[TEST] {command_text}")
        intent = parser.parse(command_text)
        print(f"[INTENT] {intent}")
        result = executor.execute(intent)
        print(f"[RESULT] {result}")

    print(f"\n[INFO] Smoke test finished at {datetime.now():%Y-%m-%d %H:%M:%S}")


if __name__ == "__main__":
    main()
