"use client";

import { CollaborationCaret } from "@tiptap/extension-collaboration-caret";
import { Collaboration } from "@tiptap/extension-collaboration";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { useEffect, useState } from "react";
import { WebsocketProvider } from "y-websocket";
import * as Y from "yjs";

type EditorProps = {
  roomName?: string;
};

export default function Editor({ roomName = "agent-sync-room" }: EditorProps) {
  const [ydoc, setYdoc] = useState<Y.Doc | null>(null);
  const [provider, setProvider] = useState<WebsocketProvider | null>(null);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    const doc = new Y.Doc();
    const wsProvider = new WebsocketProvider(
      "ws://localhost:8001",
      roomName,
      doc,
    );

    const handleStatus = (event: { status: string }) => {
      setConnected(event.status === "connected");
    };
    wsProvider.on("status", handleStatus);

    setYdoc(doc);
    setProvider(wsProvider);

    return () => {
      wsProvider.off("status", handleStatus);
      wsProvider.destroy();
      doc.destroy();
    };
  }, [roomName]);

  const editor = useEditor(
    {
      immediatelyRender: false,
      extensions:
        ydoc && provider
          ? [
              StarterKit.configure({ undoRedo: false }),
              Collaboration.configure({ document: ydoc }),
              CollaborationCaret.configure({
                provider,
                user: { name: "Human (You)", color: "#3b82f6" },
              }),
            ]
          : [StarterKit],
      editorProps: {
        attributes: {
          class:
            "prose prose-sm sm:prose lg:prose-lg xl:prose-2xl mx-auto focus:outline-none min-h-[400px] text-black",
        },
      },
    },
    [ydoc, provider],
  );

  return (
    <div className="w-full bg-white border border-gray-300 rounded-xl p-6 shadow-sm">
      <div className="flex items-center gap-2 mb-4 pb-4 border-b border-gray-100">
        <span
          aria-hidden
          className={`size-3 rounded-full ${connected ? "bg-green-500" : "bg-red-500"}`}
        />
        <span className="text-sm text-gray-500 font-medium text-pretty">
          {connected
            ? "Connected to Yjs WebSocket Server"
            : "Connecting to Yjs WebSocket Server..."}
        </span>
      </div>
      {editor ? (
        <EditorContent editor={editor} />
      ) : (
        <div className="min-h-[400px] animate-pulse rounded-md bg-gray-50" />
      )}
    </div>
  );
}
