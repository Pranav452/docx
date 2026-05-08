"use client";

import dynamic from "next/dynamic";
import { useState } from "react";

const Editor = dynamic(() => import("@/components/Editor"), {
  ssr: false,
  loading: () => (
    <div className="w-full bg-white border border-gray-300 rounded-xl p-6 shadow-sm text-gray-500 min-h-[400px] flex items-center justify-center">
      Loading Workspace...
    </div>
  ),
});

export default function Home() {
  const [prompt, setPrompt] = useState("");
  const [isDispatching, setIsDispatching] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const triggerAgent = async () => {
    if (!prompt.trim() || isDispatching) return;
    setIsDispatching(true);
    setError(null);
    try {
      const res = await fetch("http://localhost:8000/trigger-agent", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt, room_name: "agent-sync-room" }),
      });
      if (!res.ok) {
        throw new Error(`Backend responded with ${res.status}`);
      }
      setPrompt("");
    } catch (err) {
      const message = err instanceof Error ? err.message : "Unknown error";
      setError(`Failed to dispatch agent: ${message}`);
    } finally {
      setIsDispatching(false);
    }
  };

  return (
    <main className="min-h-dvh bg-gray-50 text-gray-900 font-sans p-8 md:p-16">
      <div className="max-w-4xl mx-auto space-y-8">
        <header>
          <h1 className="text-4xl font-extrabold tracking-tight text-gray-900 text-balance">
            AgentSync
          </h1>
          <p className="text-lg text-gray-500 mt-2 text-pretty">
            Multi-Agent Collaborative CRDT Workspace
          </p>
        </header>

        <section
          aria-label="Dispatch agent"
          className="bg-white p-2 rounded-xl border border-gray-200 shadow-sm flex items-center gap-2"
        >
          <input
            type="text"
            value={prompt}
            onChange={(event) => setPrompt(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                triggerAgent();
              }
            }}
            placeholder="Ask the AI agent to research or write something..."
            className="flex-1 bg-transparent p-3 outline-none text-gray-800 placeholder:text-gray-400"
          />
          <button
            type="button"
            onClick={triggerAgent}
            disabled={isDispatching || !prompt.trim()}
            className="bg-blue-600 text-white px-6 py-3 rounded-lg font-semibold hover:bg-blue-700 transition disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isDispatching ? "Dispatching..." : "Dispatch Agent"}
          </button>
        </section>

        {error ? (
          <p
            role="alert"
            className="text-sm font-medium text-red-600 text-pretty"
          >
            {error}
          </p>
        ) : null}

        <Editor roomName="agent-sync-room" />
      </div>
    </main>
  );
}
