import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import { Navbar } from "@/components/Navbar";
import { GoldButton } from "@/components/GoldButton";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  FileText,
  Loader2,
  Search,
  Upload,
} from "lucide-react";
import { createSimulation, extractCase, type ExtractCaseResponse } from "@/lib/api";
import { saveExtraction, saveSimulationId } from "@/lib/court-session";

export const Route = createFileRoute("/intake")({
  head: () => ({
    meta: [
      { title: "Submit Case - Justice League" },
      {
        name: "description",
        content: "Upload or paste case details for AI analysis before simulation begins.",
      },
      { property: "og:title", content: "Submit Case - Justice League" },
      { property: "og:description", content: "Submit your case for AI legal analysis." },
    ],
  }),
  component: Intake,
});

function Intake() {
  const navigate = useNavigate();
  const [mode, setMode] = useState<"upload" | "text">("text");
  const [text, setText] = useState("");
  const [analyzing, setAnalyzing] = useState(false);
  const [starting, setStarting] = useState(false);
  const [analysis, setAnalysis] = useState<ExtractCaseResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const analyze = async () => {
    if (!text.trim()) {
      setError("Paste or upload a case document first.");
      return;
    }

    setAnalyzing(true);
    setAnalysis(null);
    setError(null);
    try {
      const response = await extractCase(text);
      saveExtraction(response);
      setAnalysis(response);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Case analysis failed.");
    } finally {
      setAnalyzing(false);
    }
  };

  const startSimulation = async () => {
    if (!analysis) return;

    setStarting(true);
    setError(null);
    try {
      const response = await createSimulation(analysis.extraction.case_input);
      saveSimulationId(response.simulation_id);
      navigate({ to: "/courtroom" });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start simulation.");
    } finally {
      setStarting(false);
    }
  };

  const readFile = async (file: File | undefined) => {
    if (!file) return;
    setError(null);
    setText(await file.text());
  };

  return (
    <div className="min-h-screen pt-24 pb-12 px-6">
      <Navbar />
      <div className="mx-auto max-w-7xl">
        <div className="mb-10 text-center animate-[fade-in-up_0.6s_ease-out]">
          <p className="text-xs tracking-[0.4em] text-gold/70">CHAMBER / INTAKE</p>
          <h1 className="mt-2 font-serif text-4xl md:text-5xl text-shimmer">Submit Your Case</h1>
          <p className="mt-3 text-muted-foreground">The Court awaits your filing.</p>
        </div>

        <div className="grid gap-6 lg:grid-cols-2">
          <section className="game-card p-6 animate-[fade-in-up_0.7s_ease-out]">
            <h2 className="font-pixel text-sm text-gold mb-2">CASE FILING</h2>
            <p className="text-xs text-muted-foreground mb-5 font-pixel leading-relaxed">
              Upload or paste case details.
            </p>

            <div className="flex gap-2 mb-5">
              {(["upload", "text"] as const).map((m) => (
                <button
                  key={m}
                  onClick={() => setMode(m)}
                  className={`flex-1 flex items-center justify-center gap-2 py-2.5 px-3 font-pixel text-[10px] rounded border-[3px] transition-all ${
                    mode === m
                      ? "bg-gold text-primary-foreground border-[oklch(0.18_0.02_250)] shadow-[0_3px_0_oklch(0.18_0.02_250)] -translate-y-0.5"
                      : "bg-background/60 text-muted-foreground border-[oklch(0.18_0.02_250)] hover:text-gold hover:border-gold/60"
                  }`}
                >
                  {m === "upload" ? <Upload className="h-3.5 w-3.5" /> : <FileText className="h-3.5 w-3.5" />}
                  {m === "upload" ? "UPLOAD" : "PASTE"}
                </button>
              ))}
            </div>

            {mode === "upload" ? (
              <label className="flex flex-col items-center justify-center h-64 input-game cursor-pointer hover:border-gold-bright transition-all">
                <Upload className="h-10 w-10 text-gold mb-3 animate-[bounce-soft_1.6s_ease-in-out_infinite]" />
                <p className="font-pixel text-[11px] text-foreground">DROP CASE FILE</p>
                <p className="font-pixel text-[9px] text-muted-foreground mt-2">TXT / MD</p>
                <input
                  type="file"
                  accept=".txt,.md,text/plain,text/markdown"
                  className="hidden"
                  onChange={(event) => readFile(event.target.files?.[0])}
                />
              </label>
            ) : (
              <textarea
                value={text}
                onChange={(event) => setText(event.target.value)}
                placeholder="Paste case narrative, FIR, or affidavit..."
                className="input-game h-64 resize-none"
              />
            )}

            {error && (
              <div className="mt-4 rounded-md border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive">
                {error}
              </div>
            )}

            <div className="mt-6 flex justify-end">
              <GoldButton onClick={analyze} disabled={analyzing || starting}>
                {analyzing ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" /> Analyzing
                  </>
                ) : (
                  "Analyze Case"
                )}
              </GoldButton>
            </div>
          </section>

          <section className="game-card p-6 min-h-[500px] animate-[fade-in-up_0.85s_ease-out]">
            <h2 className="font-serif text-2xl text-gold mb-5">AI Analysis</h2>

            {analyzing && (
              <div className="flex flex-col items-center justify-center h-full gap-4 animate-[fade-in_0.3s]">
                <Loader2 className="h-12 w-12 text-gold animate-spin" />
                <p className="text-sm text-muted-foreground tracking-wider">EXAMINING EVIDENCE...</p>
              </div>
            )}

            {!analyzing && !analysis && (
              <div className="flex flex-col items-center justify-center h-full text-center text-muted-foreground">
                <Search className="h-12 w-12 mb-3 opacity-40" />
                <p className="text-sm">Submit a case to begin AI examination.</p>
              </div>
            )}

            {analysis && (
              <div className="space-y-5 animate-[fade-in-up_0.5s]">
                <div className="grid grid-cols-2 gap-3 text-sm">
                  <Field label="Case" value={analysis.summary.case_title} wide />
                  <Field label="Type" value={analysis.summary.case_type} />
                  <Field label="Jurisdiction" value={analysis.summary.jurisdiction} />
                  <Field label="Parties" value={analysis.summary.parties.join(", ") || "Unknown"} wide />
                  <Field label="Charges" value={analysis.summary.claims_or_charges.join(", ") || "Unknown"} wide />
                  <Field label="Evidence" value={`${analysis.summary.evidence_count} items`} />
                  <Field label="Witnesses" value={`${analysis.summary.witness_count}`} />
                </div>

                <Block icon={<AlertTriangle className="h-4 w-4" />} title="Warnings" tone="warn">
                  {(analysis.summary.warnings.length ? analysis.summary.warnings : ["No warnings returned."]).map((w, i) => (
                    <li key={i}>{w}</li>
                  ))}
                </Block>

                <Block icon={<Search className="h-4 w-4" />} title="Contradictions" tone="warn">
                  {(analysis.summary.contradictions.length ? analysis.summary.contradictions : ["No contradictions returned."]).map((c, i) => (
                    <li key={i}>{c}</li>
                  ))}
                </Block>

                <div className="flex items-center justify-between rounded-md border border-gold/30 bg-gold/5 p-4">
                  <div className="flex items-center gap-3">
                    <CheckCircle2 className="h-6 w-6 text-gold" />
                    <div>
                      <p className="font-serif text-gold">Status: {statusLabel(analysis.summary.ready_status)}</p>
                      <p className="text-xs text-muted-foreground">
                        Confidence Score: {Math.round(analysis.summary.extraction_confidence * 100)}%
                      </p>
                    </div>
                  </div>
                  <div className="w-24 h-2 rounded-full bg-background overflow-hidden">
                    <div
                      className="h-full gradient-gold"
                      style={{ width: `${Math.round(analysis.summary.extraction_confidence * 100)}%` }}
                    />
                  </div>
                </div>

                <GoldButton className="w-full" onClick={startSimulation} disabled={starting}>
                  {starting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" /> Starting
                    </>
                  ) : (
                    <>
                      Start Simulation
                      <ArrowRight className="h-4 w-4" />
                    </>
                  )}
                </GoldButton>
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}

function Field({ label, value, wide }: { label: string; value: string; wide?: boolean }) {
  return (
    <div className={`rounded-md bg-background/40 border border-border/60 px-3 py-2 ${wide ? "col-span-2" : ""}`}>
      <p className="text-[10px] tracking-[0.2em] text-muted-foreground uppercase">{label}</p>
      <p className="text-foreground mt-0.5">{value}</p>
    </div>
  );
}

function Block({
  icon,
  title,
  tone,
  children,
}: {
  icon: React.ReactNode;
  title: string;
  tone: "warn" | "info";
  children: React.ReactNode;
}) {
  const color = tone === "warn" ? "text-destructive" : "text-gold";
  return (
    <div>
      <div className={`flex items-center gap-2 mb-2 font-serif text-sm tracking-wider ${color}`}>
        {icon} {title.toUpperCase()}
      </div>
      <ul className="space-y-1 text-xs text-muted-foreground list-disc list-inside pl-1">{children}</ul>
    </div>
  );
}

function statusLabel(status: string) {
  if (status === "ready") return "Ready for Trial";
  if (status === "needs_minor_clarification") return "Needs Minor Clarification";
  return "Insufficient Detail";
}
