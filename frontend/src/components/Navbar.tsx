import { Link } from "@tanstack/react-router";
import { Scale } from "lucide-react";

export function Navbar() {
  return (
    <nav className="fixed top-0 left-0 right-0 z-50 border-b-[3px] border-gold bg-background/85 backdrop-blur-md shadow-[0_4px_0_oklch(0.18_0.02_250)]">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-3">
        <Link to="/" className="flex items-center gap-3 group">
          <span className="coin animate-[bounce-soft_1.6s_ease-in-out_infinite]">
            <Scale className="h-3.5 w-3.5" />
          </span>
          <span className="font-pixel text-[11px] text-gold-bright">JUSTICE LEAGUE</span>
        </Link>
        <div className="flex items-center gap-4 font-pixel text-[9px] text-muted-foreground">
          <Link to="/intake" className="hover:text-gold transition-colors">CASES</Link>
          <a href="#about" className="hover:text-gold transition-colors hidden sm:inline">ABOUT</a>
          <a href="#docs" className="hover:text-gold transition-colors hidden sm:inline">DOCS</a>
        </div>
      </div>
    </nav>
  );
}
