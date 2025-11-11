\
import React, { useEffect, useRef, useState } from "react";

/**
 * Endnutzer-Widget mit Button „Ich habe eine Frage“
 * -------------------------------------------------
 * Props: { apiUrl: string }
 */
export default function SimpleChatWidget({ apiUrl }: { apiUrl: string }) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<
    Array<{
      id: string;
      role: "user" | "assistant" | "status";
      text: string;
      sources?: Array<{ source?: string; title?: string }>;
    }>
  >([]);

  const bodyRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = bodyRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages]);

  async function send() {
    const q = question.trim();
    if (!q || busy) return;
    setBusy(true);
    setMessages((m) => [...m, { id: Date.now().toString(), role: "user", text: q }]);
    setMessages((m) => [...m, { id: "status", role: "status", text: "Denke nach…" }]);

    try {
      const res = await fetch(apiUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_id: "web-guest", question: q }),
        credentials: "include",
      });
      setMessages((m) => m.filter((x) => x.role !== "status"));
      if (!res.ok) {
        setMessages((m) => [...m, { id: "error", role: "assistant", text: "Fehler beim Abruf." }]);
        return;
      }
      const data = await res.json();
      setMessages((m) => [
        ...m,
        {
          id: "a" + Date.now(),
          role: "assistant",
          text: data.answer ?? "(keine Antwort)",
          sources: (data.sources as Array<{ source?: string; title?: string }>) || [],
        },
      ]);
    } catch (e) {
      console.error(e);
      setMessages((m) => [
        ...m.filter((x) => x.role !== "status"),
        { id: "err", role: "assistant", text: "Verbindungsfehler." },
      ]);
    } finally {
      setBusy(false);
      setQuestion("");
    }
  }

  return (
    <div className="fixed right-4 bottom-4 z-[9999]">
      {!open && (
        <button
          onClick={() => setOpen(true)}
          className="px-5 py-3 rounded-full bg-[#2156f3] text-white font-semibold shadow-lg hover:brightness-110"
        >
          Ich habe eine Frage
        </button>
      )}

      {open && (
        <div className="w-[360px] h-[520px] max-w-[calc(100vw-2rem)] rounded-2xl border border-[#223055] bg-gradient-to-b from-[#0e1730] to-[#0b1020] shadow-2xl flex flex-col overflow-hidden">
          <div className="flex items-center justify-between px-4 py-3 border-b border-[#223055] bg-[#121a2e]/70">
            <div className="font-bold text-white">Netzwerk‑Assistent</div>
            <button
              onClick={() => setOpen(false)}
              className="text-[#9bb0ff] border border-[#223055] rounded-md px-2 py-1 hover:bg-white/5"
            >
              ×
            </button>
          </div>

          <div ref={bodyRef} className="flex-1 overflow-y-auto p-4 space-y-3 text-white text-sm">
            {messages.length === 0 && (
              <div className="text-[#9bb0ff] text-xs">Hallo! Wie kann ich helfen?</div>
            )}
            {messages.map((m) => (
              <div key={m.id} className={m.role === "user" ? "text-right" : "text-left"}>
                <div
                  className={`inline-block px-3 py-2 rounded-xl border text-sm whitespace-pre-wrap ${
                    m.role === "user"
                      ? "bg-[#2156f3]/15 border-[#2a3f82]"
                      : m.role === "status"
                      ? "text-[#9bb0ff]"
                      : "bg-[#121a2e] border-[#223055]"
                  }`}
                >
                  {m.text}
                </div>

                {/* Quellen-Pills */}
                {m.role === "assistant" && m.sources && m.sources.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5 text-xs">
                    {m.sources.slice(0, 4).map((s, i) => (
                      <a
                        key={i}
                        className="border border-[#223055] rounded-full px-2 py-0.5 text-[#9bb0ff] hover:bg-white/5"
                        href={s.source || "#"}
                        target="_blank"
                        rel="noreferrer noopener"
                        title={s.source}
                      >
                        {s.title ? s.title : `Quelle ${i + 1}`}
                      </a>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>

          <div className="border-t border-[#223055] p-2 bg-[#0e1530]">
            <div className="flex gap-2">
              <input
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && send()}
                disabled={busy}
                placeholder="Frage eingeben…"
                className="flex-1 px-3 py-2 rounded-lg border border-[#223055] bg-[#0b122b] text-white placeholder:text-[#9bb0ff] focus:outline-none"
              />
              <button
                onClick={send}
                disabled={busy}
                className="px-3 rounded-lg border border-[#1d3fb6] bg-[#2156f3] text-white font-semibold disabled:opacity-60"
              >
                Senden
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
