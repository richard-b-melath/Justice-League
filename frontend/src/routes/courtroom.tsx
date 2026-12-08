import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useEffect, useRef, useState } from "react";
import { Navbar } from "@/components/Navbar";
import { GoldButton } from "@/components/GoldButton";
import { Loader2 } from "lucide-react";
import { createSimulation, runNextRound, type AgentTurnEvent } from "@/lib/api";
import {
  loadExtraction,
  loadSimulationId,
  saveLastRound,
  saveSimulationId,
} from "@/lib/court-session";

export const Route = createFileRoute("/courtroom")({
  head: () => ({
    meta: [
      { title: "Courtroom Simulation - Justice League" },
      {
        name: "description",
        content: "Live AI courtroom simulation: prosecution, defense, and judge agents debate in real time.",
      },
      { property: "og:title", content: "Courtroom Simulation" },
      { property: "og:description", content: "Watch AI agents argue your case live." },
    ],
  }),
  component: Courtroom,
});

type Actor = "judge" | "lawyer1" | "lawyer2" | "complainant" | "accused" | "none";

interface Message {
  actor: Actor;
  label: string;
  text: string;
}

const STAGE = {
  background: "/Ai court room background.png",
  judgeNormal: "/Normal Judge.png",
  judgeTalking: "/Talking Judge.png",
  judgeHammer: "/Hammer Judge.png",
  lawyer1Normal: "/Normal Lawyer1.png",
  lawyer1Talking: "/Talking Lawyer 1.png",
  lawyer2Normal: "/Normal Lawyer 2.png",
  lawyer2Talking: "/Talking Lawyer2.png",
  complainant: "/Complaintant.png",
  accused: "/Accused.png",
};

const BUBBLE_POSITION: Record<Actor, string> = {
  judge: "left-[42%] top-[11%] max-w-[32%]",
  lawyer1: "left-[8%] top-[36%] max-w-[31%]",
  lawyer2: "right-[7%] top-[36%] max-w-[31%]",
  complainant: "left-[18%] bottom-[18%] max-w-[28%]",
  accused: "right-[17%] bottom-[18%] max-w-[28%]",
  none: "left-1/2 top-1/2 max-w-[32%]",
};

function Courtroom() {
  const navigate = useNavigate();
  const hasRunRef = useRef(false);
  const timersRef = useRef<number[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [activeMessage, setActiveMessage] = useState<Message | null>(null);
  const [activeActor, setActiveActor] = useState<Actor>("none");
  const [talkFrame, setTalkFrame] = useState(false);
  const [caseTitle, setCaseTitle] = useState("Court Simulation");
  const [round, setRound] = useState(1);
  const [maxRounds, setMaxRounds] = useState(3);
  const [scores, setScores] = useState({ prosecution: 0, defense: 0, evidence: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [roundComplete, setRoundComplete] = useState(false);
  const [shouldContinue, setShouldContinue] = useState(false);

  useEffect(() => {
    if (activeActor === "none") {
      setTalkFrame(false);
      return;
    }

    const interval = window.setInterval(() => setTalkFrame((frame) => !frame), 320);
    return () => window.clearInterval(interval);
  }, [activeActor]);

  useEffect(() => {
    if (hasRunRef.current) return;
    hasRunRef.current = true;

    async function runRound() {
      setLoading(true);
      setError(null);
      setMessages([]);
      setActiveMessage(null);
      setActiveActor("none");
      setRoundComplete(false);

      try {
        let simulationId = loadSimulationId();
        const extraction = loadExtraction();
        if (!simulationId && extraction) {
          const created = await createSimulation(extraction.extraction.case_input);
          simulationId = created.simulation_id;
          saveSimulationId(simulationId);
        }
        if (!simulationId) {
          navigate({ to: "/intake" });
          return;
        }

        const response = await runNextRound(simulationId);
        saveLastRound(response);
        setCaseTitle(response.state.case_input.case_title);
        setRound(response.round_result?.round_number ?? response.state.round_number);
        setMaxRounds(response.state.max_rounds);
        if (response.round_result) {
          setScores({
            prosecution: response.round_result.judge_decision.prosecution_score,
            defense: response.round_result.judge_decision.defense_score,
            evidence: response.round_result.judge_decision.evidence_score,
          });
          setShouldContinue(response.round_result.should_continue);
        }

        const agentEvents = response.events.filter((event): event is AgentTurnEvent => event.event_type === "agent_turn");
        const stagedMessages: Message[] = agentEvents.map((event) => ({
          actor: roleToActor(event.role),
          label: `${event.agent_name} / ${event.phase.replace(/_/g, " ")}`.toUpperCase(),
          text: event.content,
        }));

        const judgeEvent = response.events.find((event) => event.event_type === "judge_decision");
        if (judgeEvent) {
          stagedMessages.push({
            actor: "judge",
            label: "JUDGE EVALUATION",
            text: judgeEvent.reasoning,
          });
        }

        stagedMessages.forEach((message, index) => {
          const timer = window.setTimeout(() => {
            setMessages((prev) => [...prev, message]);
            setActiveMessage(message);
            setActiveActor(message.actor);
          }, 250 + index * 1700);
          timersRef.current.push(timer);
        });

        const doneTimer = window.setTimeout(() => {
          setActiveActor("none");
          setRoundComplete(true);
        }, 900 + stagedMessages.length * 1700);
        timersRef.current.push(doneTimer);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Could not run the next round.");
      } finally {
        setLoading(false);
      }
    }

    runRound();

    return () => {
      timersRef.current.forEach((timer) => window.clearTimeout(timer));
      timersRef.current = [];
    };
  }, [navigate]);

  const nextStep = () => {
    if (shouldContinue) {
      navigate({ to: "/summary", search: { round } });
    } else {
      navigate({ to: "/verdict" });
    }
  };

  return (
    <div className="min-h-screen bg-background pt-16 pb-6 px-4">
      <Navbar />
      <main className="mx-auto flex max-w-[1500px] flex-col gap-4">
        <div className="flex items-center justify-between rounded-lg border border-gold/25 bg-background/70 px-4 py-3 shadow-elevated backdrop-blur">
          <div className="min-w-0">
            <p className="text-[10px] tracking-[0.3em] text-muted-foreground">CASE</p>
            <p className="truncate font-serif text-gold">{caseTitle}</p>
          </div>
          <div className="text-right">
            <p className="text-[10px] tracking-[0.3em] text-muted-foreground">ROUND</p>
            <p className="font-serif text-xl text-gold-bright">
              {round} <span className="text-sm text-muted-foreground">/ {maxRounds}</span>
            </p>
          </div>
        </div>

        {error && (
          <div className="rounded-md border border-destructive/40 bg-destructive/10 p-4 text-sm text-destructive">
            {error}
          </div>
        )}

        <section className="relative overflow-hidden rounded-lg border border-gold/25 bg-black shadow-elevated">
          <div className="relative aspect-[1980/1080] w-full">
            <img src={STAGE.background} alt="" className="absolute inset-0 h-full w-full object-cover" />

            <Layer src={STAGE.complainant} alt="Complainant" />
            <Layer src={STAGE.accused} alt="Accused" />
            <Layer src={activeActor === "lawyer1" && talkFrame ? STAGE.lawyer1Talking : STAGE.lawyer1Normal} alt="Lawyer 1" />
            <Layer src={activeActor === "lawyer2" && talkFrame ? STAGE.lawyer2Talking : STAGE.lawyer2Normal} alt="Lawyer 2" />
            <Layer src={judgeImage(activeActor, talkFrame)} alt="Judge" />

            {loading && messages.length === 0 && (
              <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 bg-black/35 text-sm text-parchment backdrop-blur-[1px]">
                <Loader2 className="h-10 w-10 animate-spin text-gold" />
                Contacting the court...
              </div>
            )}

            {activeMessage && activeActor !== "none" && (
              <SpeechBubble actor={activeActor} label={activeMessage.label} text={activeMessage.text} />
            )}
          </div>
        </section>

        <div className="grid gap-4 lg:grid-cols-[1.4fr_2fr_1fr]">
          <div className="rounded-lg border border-gold/25 bg-background/75 p-4 backdrop-blur">
            <p className="mb-3 text-xs tracking-[0.3em] text-muted-foreground">LIVE SCORES</p>
            <ScoreBar label="Prosecution" value={scores.prosecution} tone="red" />
            <ScoreBar label="Defense" value={scores.defense} tone="blue" />
            <ScoreBar label="Evidence" value={scores.evidence} tone="gold" />
          </div>

          <div className="rounded-lg border border-gold/25 bg-background/75 p-4 backdrop-blur">
            <div className="mb-3 flex items-center justify-between">
              <p className="text-xs tracking-[0.3em] text-muted-foreground">TRANSCRIPT</p>
              <span className="flex items-center gap-2 text-xs text-gold">
                <span className="h-2 w-2 rounded-full bg-gold animate-pulse" /> RECORDING
              </span>
            </div>
            <div className="max-h-32 space-y-2 overflow-y-auto pr-2 text-xs">
              {messages.length === 0 && !loading && !error && (
                <p className="text-muted-foreground">The court is in session...</p>
              )}
              {messages.slice(-4).map((message, index) => (
                <p key={`${message.label}-${index}`} className="text-muted-foreground">
                  <span className="text-gold">{message.label}:</span> {message.text}
                </p>
              ))}
            </div>
          </div>

          <div className="flex flex-col justify-center gap-3">
            <GoldButton onClick={nextStep} disabled={!roundComplete || !!error}>
              {!roundComplete ? "Round Running" : shouldContinue ? "Round Summary" : "Final Verdict"}
            </GoldButton>
            <GoldButton variant="secondary" onClick={() => navigate({ to: "/verdict" })}>
              End Simulation
            </GoldButton>
          </div>
        </div>
      </main>
    </div>
  );
}

function Layer({ src, alt }: { src: string; alt: string }) {
  return <img src={src} alt={alt} className="absolute inset-0 h-full w-full object-cover" draggable={false} />;
}

function SpeechBubble({ actor, label, text }: { actor: Actor; label: string; text: string }) {
  return (
    <div
      className={`absolute z-20 rounded-lg border-2 border-gold/60 bg-parchment/95 px-4 py-3 text-primary-foreground shadow-[0_8px_30px_oklch(0_0_0_/_0.45)] ${BUBBLE_POSITION[actor]}`}
    >
      <p className="mb-1 text-[10px] font-bold tracking-[0.18em] text-[oklch(0.38_0.08_70)]">{label}</p>
      <p className="line-clamp-5 text-sm leading-relaxed">{text}</p>
      <span className={bubbleTailClass(actor)} />
    </div>
  );
}

function bubbleTailClass(actor: Actor) {
  const base = "absolute h-4 w-4 rotate-45 border-b-2 border-r-2 border-gold/60 bg-parchment/95";
  if (actor === "lawyer1" || actor === "complainant") return `${base} -bottom-2 left-8`;
  if (actor === "lawyer2" || actor === "accused") return `${base} -bottom-2 right-8`;
  return `${base} -bottom-2 left-1/2`;
}

function judgeImage(activeActor: Actor, talkFrame: boolean) {
  if (activeActor !== "judge") return STAGE.judgeNormal;
  return talkFrame ? STAGE.judgeHammer : STAGE.judgeTalking;
}

function roleToActor(role: string): Actor {
  if (role.includes("prosecution") || role.includes("plaintiff")) return "lawyer1";
  if (role.includes("defense")) return "lawyer2";
  if (role.includes("accused") || role.includes("defendant")) return "accused";
  if (role.includes("complainant") || role.includes("opposition")) return "complainant";
  if (role.includes("judge")) return "judge";
  return "judge";
}

function ScoreBar({ label, value, tone }: { label: string; value: number; tone: "red" | "blue" | "gold" }) {
  const fill = {
    red: "bg-[oklch(0.6_0.2_25)]",
    blue: "bg-[oklch(0.55_0.16_250)]",
    gold: "gradient-gold",
  }[tone];

  return (
    <div className="mb-3 last:mb-0">
      <div className="mb-1 flex justify-between text-xs">
        <span className="text-muted-foreground tracking-wider">{label}</span>
        <span className="font-mono text-gold">{value}</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full border border-border bg-background">
        <div className={`h-full ${fill} transition-all duration-1000`} style={{ width: `${value}%` }} />
      </div>
    </div>
  );
}
