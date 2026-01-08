# /voice-mode - Enable Full Voice Interaction

Enable full voice interaction mode. All questions will be asked via voice, and you can respond by speaking.

## Instructions

When voice mode is enabled:

1. **For yes/no questions**: Use `voice_confirm` tool instead of asking in text
2. **For multiple choice questions**: Use `voice_choice` tool with the options
3. **For open-ended questions**: Use `voice_ask` tool
4. **For important responses**: Use `voice_output` to speak the summary

Remember to:
- Keep spoken text concise (under 200 characters when possible)
- For technical details, still show them in text but speak a summary
- Use Chinese (Tingting voice) for Chinese users, English for others

## Example Usage

When you need to ask "Should I create a new file?":
```
Use voice_confirm with question: "Should I create a new file?"
```

When you need to ask "Which option: 1. TypeScript 2. JavaScript":
```
Use voice_choice with question: "Which language?" and options: ["TypeScript", "JavaScript"]
```

After completing a task, speak a summary:
```
Use voice_output: "Done. Created 3 new files."
```
