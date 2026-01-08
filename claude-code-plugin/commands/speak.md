# /speak - Read Response Aloud

Read the last response or specified text aloud using text-to-speech.

## Arguments

- `$ARGUMENTS` - Optional text to speak. If not provided, speak a summary of the last response.

## Instructions

Use the `voice_output` MCP tool to speak the text.

1. If `$ARGUMENTS` is provided, speak that text
2. If no arguments, summarize your last response (keep it under 200 characters) and speak it
3. For long text, summarize the key points before speaking

## Example

- `/speak` - Speaks a summary of the last response
- `/speak Hello, how are you?` - Speaks the provided text
