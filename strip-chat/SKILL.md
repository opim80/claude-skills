---
name: strip-chat
description: Make a slimmed copy of a Claude Code conversation with all tool calls, tool outputs, MCP screenshots and thinking deleted, leaving only what the user and Claude said. Use when the user asks to strip, slim, clean, trim or optimize a chat/conversation/session, or to remove screenshots or tool outputs from it.
argument-hint: "[session name or id, default: this chat]"
---

Run the script once. It never changes the original chat; it writes a new one beside it.

- This chat (no argument given): `python "${CLAUDE_SKILL_DIR}/scripts/strip_chat.py" ${CLAUDE_SESSION_ID} --current`
- Another chat: `python "${CLAUDE_SKILL_DIR}/scripts/strip_chat.py" "<name or id>"`
- Find one: `python "${CLAUDE_SKILL_DIR}/scripts/strip_chat.py" --list`

If `python` is not found, use `python3`.

Requested: $ARGUMENTS

Options, only if the user asks: `--no-images` also removes pictures the user pasted; `--dry-run` reports without writing.

If a name matches several chats, show the matches and ask which one. Then tell the user the before and after
sizes and the exact `/resume <new id>` line the script printed. Do not edit or delete the original
transcript. If the user wants the original gone, they decide that after checking the copy.
