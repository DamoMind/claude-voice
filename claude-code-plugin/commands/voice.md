# /voice - Voice Input Mode

Start voice input mode. Record your voice and send as a message.

## Instructions

Use the `voice_input` MCP tool to record and transcribe the user's voice.

1. Call `voice_input` with duration 5-10 seconds
2. The transcribed text is the user's request
3. Process the request as if they typed it

If the transcription is unclear or empty, ask the user to try again.

## Example

When user types `/voice`, you should:
1. Use `voice_input` tool to record
2. Get the transcribed text
3. Respond to their spoken request
