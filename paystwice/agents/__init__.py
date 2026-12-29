"""One file per agent. Each has:

NAME, IMAGE   the tag of IMAGE is the release under test, and the version in every saved line
VERSION       the command that prints the version; saved as it is, because agents built from source can report another one
REFUSAL       words the agent uses when it will not resume because the outcome is unknown, or None
setup(home, model_url, tool)   writes the config, returns (environment, start command, resume command)
"""
