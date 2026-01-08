#!/usr/bin/env node
/**
 * voice-claude MCP Server
 * Provides voice input (STT) and voice output (TTS) tools for Claude Code
 *
 * Copyright 2025 voice-claude contributors
 * SPDX-License-Identifier: Apache-2.0
 */

import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from "@modelcontextprotocol/sdk/types.js";
import { spawn, execSync } from "child_process";
import { existsSync, unlinkSync, statSync } from "fs";
import { tmpdir, homedir } from "os";
import { join } from "path";

// Configuration
const CONFIG = {
  language: "zh",
  ttsVoice: "Tingting",
  whisperModel: join(homedir(), ".cache/whisper/ggml-base.bin"),
  recordingTimeout: 30000, // 30 seconds max
  audioFile: join(tmpdir(), "voice_claude_recording.wav"),
};

// Check dependencies
function checkDependencies() {
  const deps = {
    sox: "brew install sox",
    "whisper-cli": "brew install whisper-cpp",
  };

  const missing = [];
  for (const [cmd, install] of Object.entries(deps)) {
    try {
      execSync(`which ${cmd}`, { stdio: "ignore" });
    } catch {
      missing.push(`${cmd} (${install})`);
    }
  }

  return missing;
}

// Record audio using sox
async function recordAudio(durationSecs = 10) {
  return new Promise((resolve, reject) => {
    const audioFile = CONFIG.audioFile;

    // Remove existing file
    if (existsSync(audioFile)) {
      unlinkSync(audioFile);
    }

    const args = [
      "-q",
      "-r", "16000",
      "-c", "1",
      audioFile,
      "trim", "0", String(durationSecs),
    ];

    const proc = spawn("rec", args);

    const timeout = setTimeout(() => {
      proc.kill("SIGTERM");
    }, CONFIG.recordingTimeout);

    proc.on("close", (code) => {
      clearTimeout(timeout);
      if (existsSync(audioFile)) {
        const stats = statSync(audioFile);
        if (stats.size > 1000) {
          resolve(audioFile);
        } else {
          reject(new Error("Recording too short"));
        }
      } else {
        reject(new Error("Recording failed"));
      }
    });

    proc.on("error", (err) => {
      clearTimeout(timeout);
      reject(err);
    });
  });
}

// Transcribe audio using whisper.cpp
async function transcribeAudio(audioFile) {
  return new Promise((resolve, reject) => {
    if (!existsSync(CONFIG.whisperModel)) {
      reject(new Error(`Whisper model not found at ${CONFIG.whisperModel}. Run: curl -L https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin -o ~/.cache/whisper/ggml-base.bin`));
      return;
    }

    const args = [
      "-m", CONFIG.whisperModel,
      "-l", CONFIG.language,
      "-f", audioFile,
      "-nt", // no timestamps
    ];

    const proc = spawn("whisper-cli", args);
    let stdout = "";
    let stderr = "";

    proc.stdout.on("data", (data) => {
      stdout += data.toString();
    });

    proc.stderr.on("data", (data) => {
      stderr += data.toString();
    });

    proc.on("close", (code) => {
      if (code === 0) {
        // Clean up whisper output
        const lines = stdout.split("\n")
          .filter(line => line.trim() && !line.startsWith("[") && !line.startsWith("whisper_"))
          .map(line => line.trim());
        resolve(lines.join(" "));
      } else {
        reject(new Error(`Whisper failed: ${stderr}`));
      }
    });

    proc.on("error", (err) => {
      reject(err);
    });
  });
}

// Speak text using macOS say
async function speakText(text, voice = CONFIG.ttsVoice) {
  return new Promise((resolve, reject) => {
    const proc = spawn("say", ["-v", voice, text]);

    proc.on("close", (code) => {
      if (code === 0) {
        resolve(true);
      } else {
        reject(new Error("TTS failed"));
      }
    });

    proc.on("error", (err) => {
      reject(err);
    });
  });
}

// Create MCP server
const server = new Server(
  {
    name: "voice-claude",
    version: "1.0.0",
  },
  {
    capabilities: {
      tools: {},
    },
  }
);

// List available tools
server.setRequestHandler(ListToolsRequestSchema, async () => {
  return {
    tools: [
      {
        name: "voice_input",
        description: "Record voice and transcribe to text. Use this when the user wants to speak instead of type. Returns the transcribed text.",
        inputSchema: {
          type: "object",
          properties: {
            duration: {
              type: "number",
              description: "Recording duration in seconds (default: 5, max: 30)",
              default: 5,
            },
            prompt: {
              type: "string",
              description: "Optional prompt to speak before recording starts",
            },
          },
        },
      },
      {
        name: "voice_output",
        description: "Speak text aloud using text-to-speech. Use this to read responses to the user.",
        inputSchema: {
          type: "object",
          properties: {
            text: {
              type: "string",
              description: "The text to speak",
            },
            voice: {
              type: "string",
              description: "Voice to use (default: Tingting for Chinese)",
              default: "Tingting",
            },
          },
          required: ["text"],
        },
      },
      {
        name: "voice_ask",
        description: "Ask a question and get voice response. Speaks the question, records answer, returns transcribed text.",
        inputSchema: {
          type: "object",
          properties: {
            question: {
              type: "string",
              description: "The question to ask (will be spoken)",
            },
            duration: {
              type: "number",
              description: "Recording duration in seconds for the answer",
              default: 5,
            },
          },
          required: ["question"],
        },
      },
      {
        name: "voice_confirm",
        description: "Ask for yes/no confirmation via voice. Returns 'yes' or 'no'.",
        inputSchema: {
          type: "object",
          properties: {
            question: {
              type: "string",
              description: "The yes/no question to ask",
            },
          },
          required: ["question"],
        },
      },
      {
        name: "voice_choice",
        description: "Present numbered options and get voice selection. Returns the selected option number.",
        inputSchema: {
          type: "object",
          properties: {
            question: {
              type: "string",
              description: "The question to ask",
            },
            options: {
              type: "array",
              items: { type: "string" },
              description: "List of options to choose from",
            },
          },
          required: ["question", "options"],
        },
      },
    ],
  };
});

// Handle tool calls
server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;

  // Check dependencies first
  const missing = checkDependencies();
  if (missing.length > 0) {
    return {
      content: [
        {
          type: "text",
          text: `Missing dependencies: ${missing.join(", ")}`,
        },
      ],
      isError: true,
    };
  }

  try {
    switch (name) {
      case "voice_input": {
        const duration = Math.min(args?.duration || 5, 30);

        // Optional prompt
        if (args?.prompt) {
          await speakText(args.prompt);
        }

        // Record and transcribe
        const audioFile = await recordAudio(duration);
        const text = await transcribeAudio(audioFile);

        return {
          content: [
            {
              type: "text",
              text: text || "(no speech detected)",
            },
          ],
        };
      }

      case "voice_output": {
        const text = args?.text;
        if (!text) {
          throw new Error("No text provided");
        }

        await speakText(text, args?.voice || CONFIG.ttsVoice);

        return {
          content: [
            {
              type: "text",
              text: `Spoke: "${text.substring(0, 100)}${text.length > 100 ? '...' : ''}"`,
            },
          ],
        };
      }

      case "voice_ask": {
        const question = args?.question;
        if (!question) {
          throw new Error("No question provided");
        }

        // Speak question
        await speakText(question);

        // Wait a bit
        await new Promise(resolve => setTimeout(resolve, 500));

        // Record answer
        const duration = Math.min(args?.duration || 5, 30);
        const audioFile = await recordAudio(duration);
        const text = await transcribeAudio(audioFile);

        return {
          content: [
            {
              type: "text",
              text: text || "(no speech detected)",
            },
          ],
        };
      }

      case "voice_confirm": {
        const question = args?.question;
        if (!question) {
          throw new Error("No question provided");
        }

        // Speak question
        await speakText(question);
        await new Promise(resolve => setTimeout(resolve, 300));

        // Record answer
        const audioFile = await recordAudio(3);
        const text = await transcribeAudio(audioFile);

        // Parse yes/no
        const lowerText = text.toLowerCase();
        const yesWords = ["yes", "yeah", "yep", "ok", "okay", "sure", "confirm", "是", "好", "对", "可以", "行", "嗯"];
        const noWords = ["no", "nope", "cancel", "deny", "不", "不是", "不行", "取消"];

        let result = "unclear";
        for (const word of yesWords) {
          if (lowerText.includes(word)) {
            result = "yes";
            break;
          }
        }
        if (result === "unclear") {
          for (const word of noWords) {
            if (lowerText.includes(word)) {
              result = "no";
              break;
            }
          }
        }

        return {
          content: [
            {
              type: "text",
              text: result,
            },
          ],
        };
      }

      case "voice_choice": {
        const { question, options } = args || {};
        if (!question || !options || !Array.isArray(options)) {
          throw new Error("Question and options array required");
        }

        // Build prompt with options
        const optionsText = options.map((opt, i) => `${i + 1}. ${opt}`).join(", ");
        const fullPrompt = `${question} ${optionsText}`;

        // Speak
        await speakText(fullPrompt);
        await new Promise(resolve => setTimeout(resolve, 300));

        // Record
        const audioFile = await recordAudio(5);
        const text = await transcribeAudio(audioFile);

        // Parse number
        const numberMap = {
          "一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
          "第一": 1, "第二": 2, "第三": 3, "第四": 4, "第五": 5,
          "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
          "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5,
        };

        let choice = null;

        // Check digits
        const digitMatch = text.match(/\d/);
        if (digitMatch) {
          choice = parseInt(digitMatch[0]);
        }

        // Check words
        if (!choice) {
          for (const [word, num] of Object.entries(numberMap)) {
            if (text.toLowerCase().includes(word)) {
              choice = num;
              break;
            }
          }
        }

        if (choice && choice >= 1 && choice <= options.length) {
          return {
            content: [
              {
                type: "text",
                text: String(choice),
              },
            ],
          };
        }

        return {
          content: [
            {
              type: "text",
              text: `Could not determine choice from: "${text}"`,
            },
          ],
          isError: true,
        };
      }

      default:
        throw new Error(`Unknown tool: ${name}`);
    }
  } catch (error) {
    return {
      content: [
        {
          type: "text",
          text: `Error: ${error.message}`,
        },
      ],
      isError: true,
    };
  }
});

// Start server
async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error("voice-claude MCP server running");
}

main().catch(console.error);
