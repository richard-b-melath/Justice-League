import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { Navbar } from "@/components/Navbar";
import { GoldButton } from "@/components/GoldButton";
import { ArrowRight, TrendingUp, Trophy } from "lucide-react";
import { lastRoundResult } from "@/lib/court-session";

interface Search {
  round?: number;
}

export const Route = createFileRoute("/summary")({
  validateSearch: (search: Record<string, unknown>): Search => ({
    round: typeof search.round === "number" ? search.round : Number(search.round ?? 1),
  }),
  head: () => ({
    meta: [
      { title: "Round Summary - Justice League" },
      { name: "description", content: "Recap of the latest courtroom round and current scores." },
    ],
  }),
  component: Summary,
});

function Summary() {
  const navigate = useNavigate();
  const result = lastRoundResult();

  if (!result) {
    return (
      <div className="min-h-screen pt-24 pb-12 px-6 flex items-center justify-center">
        <Navbar />
        <div className="w-full max-w-xl parchment-card rounded-lg p-8 text-center">
          <Trophy className="mx-auto h-12 w-12 text-gold mb-3" />
          <h1 className="font-serif text-3xl text-shimmer">No Round Found</h1>
          <p className="mt-3 text-sm text-muted-foreground">Start a simulation to generate a real round summary.</p>
          <div className="mt-6">
            <Link to="/intake">
              <GoldButton>Submit Case</GoldButton>
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const scores = {
    prosecution: result.judge_decision.prosecution_score,
    defense: result.judge_decision.defense_score,
    evidence: result.judge_decision.evidence_score,
  };
  const leading = result.current_advantage;
  const insights = [
    result.two_line_summary.summary_line_1,
    result.two_line_summary.summary_line_2,
    result.two_line_summary.key_legal_shift,
  ].filter(Boolean);

  return (
    <div className="min-h-screen pt-24 pb-12 px-6 flex items-center justify-center">
      <Navbar />
      <div className="w-full max-w-2xl parchment-card rounded-lg p-8 md:p-10 animate-[scale-in_0.5s_ease-out] shadow-gold-soft">
        <div className="text-center mb-8">
          <Trophy className="mx-auto h-12 w-12 text-gold mb-3" />
          <p className="text-xs tracking-[0.4em] text-muted-foreground">ROUND {result.round_number} COMPLETE</p>
          <h1 className="font-serif text-4xl text-shimmer mt-2">Round Complete</h1>
        </div>

        <div className="grid grid-cols-3 gap-3 mb-8">
          <ScoreCard label="Prosecution" value={scores.prosecution} highlighted={leading === "prosecution"} color="prosecution" />
          <ScoreCard label="Defense" value={scores.defense} highlighted={leading === "defense"} color="defense" />
          <ScoreCard label="Evidence" value={scores.evidence} highlighted={leading === "balanced"} color="judge" />
        </div>

        <div className="mb-8">
          <p className="text-xs tracking-[0.3em] text-gold mb-3">KEY INSIGHTS</p>
          <ul className="space-y-2">
            {insights.map((insight, index) => (
              <li key={index} className="flex gap-3 text-sm text-foreground/90">
                <TrendingUp className="h-4 w-4 text-gold flex-shrink-0 mt-0.5" />
                <span>{insight}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="rounded-md border border-gold/30 bg-gold/5 p-4 mb-8 text-center">
          <p className="text-xs tracking-[0.3em] text-gold/70 mb-1">JUDGE'S DECISION</p>
          <p className="font-serif text-lg text-gold-bright">
            {result.should_continue ? "The trial shall continue" : "Proceed to Final Verdict"}
          </p>
        </div>

        <div className="flex gap-3 justify-center">
          {result.should_continue ? (
            <GoldButton onClick={() => navigate({ to: "/courtroom" })}>
              Next Round <ArrowRight className="h-4 w-4" />
            </GoldButton>
          ) : (
            <Link to="/verdict">
              <GoldButton>
                View Final Verdict <ArrowRight className="h-4 w-4" />
              </GoldButton>
            </Link>
          )}
          <Link to="/verdict">
            <GoldButton variant="secondary">End Simulation</GoldButton>
          </Link>
        </div>
      </div>
    </div>
  );
}

function ScoreCard({
  label,
  value,
  highlighted,
  color,
}: {
  label: string;
  value: number;
  highlighted?: boolean;
  color: "prosecution" | "defense" | "judge";
}) {
  const ring = highlighted ? "border-gold shadow-gold animate-[glow-pulse_2s_ease-in-out_infinite]" : "border-border";
  const text = color === "prosecution" ? "text-[oklch(0.7_0.2_25)]" : color === "defense" ? "text-[oklch(0.7_0.16_250)]" : "text-gold";
  return (
    <div className={`rounded-lg border ${ring} bg-background/60 p-4 text-center transition-all`}>
      <p className="text-[10px] tracking-[0.2em] text-muted-foreground">{label.toUpperCase()}</p>
      <p className={`font-serif text-3xl mt-2 ${text}`}>{value}</p>
    </div>
  );
}
