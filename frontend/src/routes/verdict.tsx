import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useEffect, useMemo, useState } from "react";
import { Navbar } from "@/components/Navbar";
import { Particles } from "@/components/Particles";
import { GoldButton } from "@/components/GoldButton";
import { FileText, Gavel, Loader2, RotateCcw, Volume2, VolumeX } from "lucide-react";
import { getTranscript, type Transcript } from "@/lib/api";
import {
  lastRoundResult,
  loadSimulationId,
  loadTranscript,
  resetCourtSession,
  saveTranscript,
} from "@/lib/court-session";

export const Route = createFileRoute("/verdict")({
  head: () => ({
    meta: [
      { title: "Final Verdict - Justice League" },
      { name: "description", content: "The judge delivers the final verdict in the AI courtroom simulation." },
      { property: "og:title", content: "Final Verdict - Justice League" },
      { property: "og:description", content: "The verdict is in." },
    ],
  }),
  component: Verdict,
});

function Verdict() {
  const navigate = useNavigate();
  const [sound, setSound] = useState(false);
  const [showTranscript, setShowTranscript] = useState(false);
  const [transcript, setTranscript] = useState<Transcript | null>(() => loadTranscript());
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const roundResult = lastRoundResult();

  useEffect(() => {
    const simulationId = loadSimulationId();
    if (!simulationId) return;

    setLoading(true);
    getTranscript(simulationId)
      .then((response) => {
        saveTranscript(response);
        setTranscript(response);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Could not load transcript."))
      .finally(() => setLoading(false));
  }, []);

  const verdict = transcript?.final_verdict?.verdict ?? roundResult?.judge_decision.verdict ?? "No final verdict yet";
  const adverseVerdict = verdict.toLowerCase().includes("guilty") && !verdict.toLowerCase().includes("not guilty");
  const reasoning =
    transcript?.final_verdict?.reasoning ??
    roundResult?.judge_decision.reasoning ??
    "Run the courtroom simulation to generate judge reasoning.";
  const finalScores = {
    prosecution: roundResult?.judge_decision.prosecution_score ?? 0,
    defense: roundResult?.judge_decision.defense_score ?? 0,
    evidence: roundResult?.judge_decision.evidence_score ?? 0,
  };
  const transcriptLines = useMemo(() => {
    if (!transcript) return [];
    return transcript.rounds.flatMap((round) =>
      round.submissions.map((submission) => ({
        round: round.round_number,
        speaker: submission.speaker,
        text: submission.text,
      })),
    );
  }, [transcript]);

  const newCase = () => {
    resetCourtSession();
    navigate({ to: "/intake" });
  };

  return (
    <div className="relative min-h-screen overflow-hidden">
      <Navbar />
      <Particles count={50} />
      <div className="absolute inset-0 bg-gradient-to-b from-background via-background to-[oklch(0.04_0.02_30)]" />

      <main className="relative z-10 min-h-screen pt-24 pb-12 px-6 flex flex-col items-center justify-center">
        <div className="text-center max-w-3xl">
          <div className="flex justify-center mb-6">
            <Gavel
              className="h-20 w-20 text-gold drop-shadow-[0_0_30px_rgba(212,175,55,0.8)]"
              style={{ animation: "gavel 1s ease-out" }}
            />
          </div>

          <p className="text-xs tracking-[0.5em] text-gold/70">THE COURT RULES</p>
          <h1 className="mt-3 font-serif text-5xl md:text-7xl text-shimmer animate-[fade-in-up_1s_ease-out]">
            FINAL VERDICT
          </h1>

          <div className="my-8 h-px w-64 mx-auto bg-gradient-to-r from-transparent via-gold to-transparent" />

          {loading ? (
            <div className="flex justify-center py-12">
              <Loader2 className="h-12 w-12 animate-spin text-gold" />
            </div>
          ) : (
            <div className="animate-[scale-in_0.8s_ease-out_0.4s_both]">
              <p
                className={`font-serif text-5xl md:text-7xl font-black tracking-[0.1em] ${
                  adverseVerdict || verdict.toLowerCase().includes("liable")
                    ? "text-[oklch(0.7_0.22_25)]"
                    : "text-[oklch(0.75_0.18_150)]"
                }`}
              >
                {verdict}
              </p>
            </div>
          )}

          {error && (
            <div className="mt-6 rounded-md border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive">
              {error}
            </div>
          )}

          <div className="mt-10 grid grid-cols-3 gap-3 max-w-xl mx-auto animate-[fade-in-up_0.8s_ease-out_0.8s_both]">
            <Stat label="Prosecution" value={finalScores.prosecution} />
            <Stat label="Defense" value={finalScores.defense} />
            <Stat label="Evidence" value={finalScores.evidence} />
          </div>

          <div className="mt-8 parchment-card rounded-lg p-5 text-left animate-[fade-in-up_0.8s_ease-out_1s_both]">
            <p className="text-xs tracking-[0.3em] text-gold mb-2">JUDGE'S REASONING</p>
            <p className="text-sm text-foreground/90 italic font-serif leading-relaxed">"{reasoning}"</p>
            <p className="mt-3 text-right text-xs text-muted-foreground">- Hon. Justice AI</p>
          </div>

          {showTranscript && (
            <div className="mt-6 parchment-card rounded-lg p-5 text-left text-xs space-y-2 max-h-64 overflow-y-auto animate-[fade-in_0.4s]">
              <p className="text-gold font-serif text-sm mb-2">FULL TRANSCRIPT</p>
              {transcriptLines.length ? (
                transcriptLines.map((line, index) => (
                  <p key={index}>
                    <span className="text-gold">ROUND {line.round} / {line.speaker}:</span> {line.text}
                  </p>
                ))
              ) : (
                <p className="text-muted-foreground">No transcript is available yet.</p>
              )}
            </div>
          )}

          <div className="mt-10 flex flex-wrap gap-4 justify-center animate-[fade-in-up_0.8s_ease-out_1.2s_both]">
            <GoldButton variant="secondary" onClick={() => setShowTranscript((s) => !s)}>
              <FileText className="h-4 w-4" />
              {showTranscript ? "Hide" : "View"} Transcript
            </GoldButton>
            <GoldButton onClick={newCase}>
              <RotateCcw className="h-4 w-4" />
              New Case
            </GoldButton>
            <button
              onClick={() => setSound((s) => !s)}
              aria-label="Toggle sound"
              className="inline-flex items-center justify-center h-12 w-12 rounded-full border border-gold/40 text-gold hover:bg-gold/10 transition"
            >
              {sound ? <Volume2 className="h-4 w-4" /> : <VolumeX className="h-4 w-4" />}
            </button>
          </div>
        </div>
      </main>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-md border border-gold/30 bg-background/50 p-3">
      <p className="text-[10px] tracking-[0.2em] text-muted-foreground">{label.toUpperCase()}</p>
      <p className="font-serif text-2xl text-gold mt-1">{value}</p>
    </div>
  );
}
