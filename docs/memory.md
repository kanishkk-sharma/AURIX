# Memory (0.6)
Stored in data/draevik.db (unencrypted, not committed). Facts are saved only after a Y
keypress. History is recorded while memory is on. Manage from backend/:

    python -m app.memory list
    python -m app.memory add "text"
    python -m app.memory edit 1 "new text"
    python -m app.memory delete 1
    python -m app.memory search word
    python -m app.memory clear-history
    python -m app.memory off    # or on

Deleting a memory does not remove it from history: use clear-history.
Saved memories and search results are sent to the AI provider.
