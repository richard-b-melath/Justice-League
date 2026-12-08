import { createFileRoute, Link } from "@tanstack/react-router";
import heroImg from "@/assets/courtroom-hero.jpg";
import { Navbar } from "@/components/Navbar";
import { Particles } from "@/components/Particles";
import { GoldButton } from "@/components/GoldButton";
import { Gavel, ArrowRight } from "lucide-react";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "Justice League - Enter the Arena of Legal Intelligence" },
      { name: "description", content: "A cinematic AI-powered courtroom simulation game. Submit a case and watch AI agents argue before a digital judge." },
      { property: "og:title", content: "Justice League" },
      { property: "og:description", content: "Enter the arena of legal intelligence." },
    ],
  }),
  component: Home,
});

function Home() {
  return (
    <div className="relative min-h-screen overflow-hidden">
      <Navbar />

      {/* Hero background */}
      <div className="absolute inset-0">
        <img
          src={heroImg}
          alt="Cinematic courtroom interior with golden light"
          width={1920}
          height={1080}
          className="h-full w-full object-cover"
        />
        <div className="absolute inset-0 gradient-overlay" />
        <div className="absolute inset-0 bg-background/40" />
      </div>

      <Particles count={40} />

      {/* Content */}
      <main className="relative z-10 flex min-h-screen flex-col items-center justify-center px-6 text-center">
        <div className="animate-[fade-in-up_0.9s_ease-out]">
          <Gavel
            className="mx-auto mb-8 h-16 w-16 text-gold drop-shadow-[0_0_25px_rgba(212,175,55,0.7)]"
            style={{ animation: "float 4s ease-in-out infinite" }}
          />
        </div>

        <h1 className="font-serif text-6xl font-black tracking-[0.15em] sm:text-7xl md:text-8xl lg:text-9xl text-shimmer animate-[fade-in-up_1s_ease-out]">
          JUSTICE LEAGUE
        </h1>

        <div className="mt-4 h-px w-48 bg-gradient-to-r from-transparent via-gold to-transparent animate-[fade-in_1.4s_ease-out]" />

        <p className="mt-6 max-w-xl font-serif text-lg italic text-parchment/80 animate-[fade-in-up_1.2s_ease-out] sm:text-xl">
          Enter the arena of legal intelligence.
        </p>

        <p className="mt-4 max-w-md text-sm tracking-wide text-muted-foreground animate-[fade-in_1.5s_ease-out]">
          Where prosecution and defense AI clash before the digital bench.
        </p>

        <div className="mt-12 animate-[fade-in-up_1.4s_ease-out]">
          <Link to="/intake">
            <GoldButton className="text-base px-10 py-4 animate-[glow-pulse_3s_ease-in-out_infinite]">
              Enter Court
              <ArrowRight className="h-4 w-4" />
            </GoldButton>
          </Link>
        </div>

        <div className="absolute bottom-8 left-1/2 -translate-x-1/2 text-xs tracking-[0.4em] text-muted-foreground/60">
          EST. MMXXV  ·  CHAMBER OF JUSTICE
        </div>
      </main>
    </div>
  );
}
