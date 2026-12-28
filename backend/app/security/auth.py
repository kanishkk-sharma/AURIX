import secrets

def token_ok(header: str, expected: str) -> bool:
    """Bearer check. A short or missing server token disables access."""
    if len(expected) < 32:
        return False
    return secrets.compare_digest(header.encode(), f"Bearer {expected}".encode())
