"""python -m app.memory list | add | edit | delete | search | clear-history | on | off"""
import sys

from ..tools import registry


def main(argv: list[str]) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    store = registry.memory()
    match argv:
        case ["list"]:
            print(f"Memory is {'on' if store.enabled else 'off'}")
            for i, text in store.all():
                print(f"[{i}] {text}")
        case ["add", text]:
            print("Saved", store.add(text))
        case ["edit", i, text]:
            print("Updated" if store.update(int(i), text) else "No such memory")
        case ["delete", i]:
            print("Deleted" if store.delete(int(i)) else "No such memory")
        case ["search", text]:
            for row in store.search_history(text):
                print(*row, sep=" | ")
        case ["clear-history"]:
            store.clear_history()
            print("History cleared")
        case ["on" | "off" as state]:
            store.set_enabled(state == "on")
            print("Memory", state)
        case _:
            print(__doc__)


main(sys.argv[1:])
