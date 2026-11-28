from modules.brain.router import ask, PROVIDERS
from modules.brain.memory import save, load, clear

provider = "auto"

print("""
===================================
       AION MULTI-MODEL BRAIN
===================================
Providers: auto, groq, openrouter, gemini, openai

Commands:
  /provider auto
  /provider groq
  /provider openrouter
  /provider gemini
  /provider openai
  /providers
  /memory
  /clear
  /exit
===================================
""")

while True:
    try:
        message = input(f"AION[{provider}]> ").strip()

        if not message:
            continue

        if message == "/exit":
            print("AION brain offline.")
            break

        if message == "/providers":
            print("Available:", ", ".join(PROVIDERS))
            continue

        if message == "/memory":
            for item in load(12):
                print(f"{item['role']}: {item['content']}")
            continue

        if message == "/clear":
            if input("Erase conversation history? (y/N): ").lower() == "y":
                clear()
                print("Conversation history cleared.")
            continue

        if message.startswith("/provider "):
            selected = message.split(maxsplit=1)[1].lower()
            if selected in PROVIDERS:
                provider = selected
                print("Provider selected:", provider)
            else:
                print("Unknown provider. Use /providers.")
            continue

        history = load(12)
        save("user", message, provider)

        try:
            response = ask(message, provider, history)
            print("\nAION:", response, "\n")
            save("assistant", response, provider)
        except Exception as error:
            print("\nAION ERROR:", error, "\n")

    except (KeyboardInterrupt, EOFError):
        print("\nAION brain offline.")
        break
