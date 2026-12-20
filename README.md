# claude-skills

Skills for [Claude Code](https://code.claude.com/docs).

## strip-chat

Makes a slimmed copy of a Claude Code chat. Tool calls, tool outputs, tool screenshots and thinking are removed, so only what you and Claude said is left. The original chat is never changed.

Type `/strip-chat` for the current chat or `/strip-chat <name>` for another, then open the copy with the `/resume` line it gives you.

Needs Python 3.9 or newer.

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
