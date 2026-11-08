"""Public completion extension point. The internal engine supplies a marker."""


def complete(output):
    """Called once per successful fresh or cached invocation."""
    return None
