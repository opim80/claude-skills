# claude-skills

Skills for [Claude Code](https://code.claude.com/docs).

## strip-chat

Makes a slimmed copy of a Claude Code chat. Tool calls, tool outputs, tool screenshots and thinking are removed, so only what you and Claude said is left. The original chat is never changed.

Type `/strip-chat` for the current chat or `/strip-chat <name>` for another, then open the copy with the `/resume` line it gives you.

Needs Python 3.9 or newer.

### Example

The same chat went from 905.7k tokens to 51.8k, with no message text lost.

**Before**

![Context usage before strip-chat: 905.7k of 1m tokens](images/strip-chat-before.png)

**After**

![Context usage after strip-chat: 51.8k of 1m tokens](images/strip-chat-after.png)

### Compared with `/compact`

| | strip-chat | `/compact` |
|---|---|---|
| Your messages and Claude's replies | Kept word for word | Replaced by a summary, so details can be lost |
| Tool calls and outputs | Removed | Also dropped, apart from what the summary mentions |
| How it works | A local script; Claude doesn't read the chat to strip it | Claude has to read the full context to summarize it |
| Original chat | Untouched; you get a separate copy | Continues in the same chat |

Tip: for a very large chat, run `/strip-chat <name>` from a new chat so the big one never has to be loaded.

### Install

**Easiest:** send this to Claude Code:

```
install https://github.com/opim80/claude-skills/tree/main/strip-chat as a skill
```

Or use one of these, then start a new chat.

**Windows** (PowerShell)

```powershell
irm https://github.com/opim80/claude-skills/releases/download/strip-chat-v1.0.0/strip-chat.zip -OutFile "$env:TEMP\strip-chat.zip"; Expand-Archive "$env:TEMP\strip-chat.zip" "$HOME\.claude\skills" -Force
```

**macOS** (Terminal)

```sh
mkdir -p ~/.claude/skills && curl -fsSL https://github.com/opim80/claude-skills/releases/download/strip-chat-v1.0.0/strip-chat.tar.gz | tar -xz -C ~/.claude/skills
```

**Linux**

```sh
mkdir -p ~/.claude/skills && curl -fsSL https://github.com/opim80/claude-skills/releases/download/strip-chat-v1.0.0/strip-chat.tar.gz | tar -xz -C ~/.claude/skills
```

**git clone** (macOS, Linux or Git Bash)

```sh
git clone https://github.com/opim80/claude-skills.git && mkdir -p ~/.claude/skills && cp -r claude-skills/strip-chat ~/.claude/skills/
```
